"""
Reader for WDC5 (and WDC4) DB2 client database files.

    t = DB2(open('Map.db2', 'rb').read())
    for id, row in t.rows():      # row: list of field values; arrays are lists
        ...
    t.string(row_ref)             # strings come back already resolved when the
                                  # caller says which fields are strings (see rows(strings=...))

DB2 files don't say which fields hold strings or floats, so callers pass a layout
(see LAYOUTS) and we decode accordingly. Encrypted sections whose key isn't loaded
come back zero-filled from CascLib; they're skipped.
"""

import struct

NONE, BITPACKED, COMMON, PALLET, PALLET_ARRAY, BITPACKED_SIGNED = range(6)


def _bits(data, bit_offset, bit_count):
    byte = bit_offset >> 3
    shift = bit_offset & 7
    nbytes = (shift + bit_count + 7) >> 3
    v = int.from_bytes(data[byte:byte + nbytes], 'little')
    return (v >> shift) & ((1 << bit_count) - 1)


class DB2:
    def __init__(self, data):
        self.data = data
        magic = data[:4]
        if magic not in (b'WDC4', b'WDC5'):
            raise ValueError(f'unsupported DB2 format {magic!r}')
        o = 4
        if magic == b'WDC5':
            self.version, = struct.unpack_from('<I', data, o)
            self.schema = data[o + 4:o + 132].split(b'\0')[0].decode()
            o += 132
        (self.record_count, self.field_count, self.record_size, self.string_table_size,
         self.table_hash, self.layout_hash, self.min_id, self.max_id, self.locale,
         self.flags, self.id_index, self.total_field_count, self.bitpacked_data_offset,
         self.lookup_column_count, field_storage_info_size, common_data_size,
         pallet_data_size, section_count) = struct.unpack_from('<4I2I3I2H7I', data, o)
        o += struct.calcsize('<4I2I3I2H7I')

        self.sections = []
        for _ in range(section_count):
            s = dict(zip(('tact_key_hash', 'file_offset', 'record_count', 'string_table_size',
                          'offset_records_end', 'id_list_size', 'relationship_data_size',
                          'offset_map_id_count', 'copy_table_count'),
                         struct.unpack_from('<Q8I', data, o)))
            self.sections.append(s)
            o += struct.calcsize('<Q8I')

        self.fields = [struct.unpack_from('<hH', data, o + i * 4) for i in range(self.total_field_count)]
        o += 4 * self.total_field_count

        self.storage = []
        for i in range(field_storage_info_size // 24):
            self.storage.append(struct.unpack_from('<HHIIIII', data, o + i * 24))
        o += field_storage_info_size

        # pallet + common data blobs, sliced per field in field order
        self.pallet = {}
        p = o
        for i, (_, _, add, st, *_r) in enumerate(self.storage):
            if st in (PALLET, PALLET_ARRAY):
                self.pallet[i] = data[p:p + add]
                p += add
        o += pallet_data_size

        self.common = {}
        p = o
        for i, (_, _, add, st, *_r) in enumerate(self.storage):
            if st == COMMON:
                self.common[i] = dict(struct.iter_unpack('<II', data[p:p + add]))
                p += add
        o += common_data_size

        if self.flags & 1:
            raise NotImplementedError('offset-map (sparse) DB2s are not supported yet')

    def rows(self, layout=None):
        """Yield (id, values). layout: optional list of type codes per field:
        's' string, 'f' float, 'i' signed int, 'u' unsigned int (default)."""
        total_records = sum(s['record_count'] for s in self.sections)
        string_base = 0       # running offset of this section's string table in the concatenation
        record_base = 0       # running count of records before this section
        for sec in self.sections:
            o = sec['file_offset']
            nrec = sec['record_count']
            recs = self.data[o:o + nrec * self.record_size]
            strtab_off = o + nrec * self.record_size
            o = strtab_off + sec['string_table_size']
            ids = list(struct.unpack_from(f'<{sec["id_list_size"] // 4}I', self.data, o))
            o += sec['id_list_size']
            copies = list(struct.iter_unpack('<II', self.data[o:o + sec['copy_table_count'] * 8]))
            o += sec['copy_table_count'] * 8
            o += sec['offset_map_id_count'] * 6
            relationship = {}
            if sec['relationship_data_size']:
                n, _mn, _mx = struct.unpack_from('<3I', self.data, o)
                for k in range(n):
                    fk, idx = struct.unpack_from('<II', self.data, o + 12 + k * 8)
                    relationship[idx] = fk

            encrypted_missing = sec['tact_key_hash'] and not any(recs)
            out = {}
            if not encrypted_missing:
                for r in range(nrec):
                    rec_off = r * self.record_size
                    values = []
                    for f in range(self.field_count):
                        values.append(self._field(recs, rec_off, f, layout,
                                                  record_base + r, total_records, string_base))
                    rid = ids[r] if ids else values[self.id_index]
                    if r in relationship:
                        values.append(relationship[r])
                    out[rid] = values
                    yield rid, values
            for new_id, src_id in copies:
                if src_id in out:
                    yield new_id, list(out[src_id])
            record_base += nrec
            string_base += sec['string_table_size']

    def _field(self, recs, rec_off, f, layout, global_rec, total_records, string_base):
        bit_off, bit_size, add, st, v1, v2, v3 = self.storage[f]
        kind = layout[f] if layout and f < len(layout) else 'u'

        if st == NONE:
            size = bit_size // 8
            count = max(1, size // 4) if kind in 'sfiu' else 1
            vals = []
            for k in range(count):
                at = rec_off + bit_off // 8 + k * 4
                raw, = struct.unpack_from('<I', recs, at)
                vals.append(self._decode(raw, kind, at, global_rec, total_records, string_base, rec_off))
            return vals[0] if count == 1 else vals
        if st in (BITPACKED, BITPACKED_SIGNED):
            raw = _bits(recs, rec_off * 8 + bit_off, bit_size)
            if st == BITPACKED_SIGNED and raw & (1 << (bit_size - 1)):
                raw -= 1 << bit_size
            return self._decode(raw & 0xFFFFFFFF if raw < 0 else raw, kind)
        if st == COMMON:
            # common-data lookups are by row id; resolved lazily in rows() would need the id.
            return ('common', f)
        if st == PALLET:
            idx = _bits(recs, rec_off * 8 + bit_off, bit_size)
            raw, = struct.unpack_from('<I', self.pallet[f], idx * 4)
            return self._decode(raw, kind)
        if st == PALLET_ARRAY:
            idx = _bits(recs, rec_off * 8 + bit_off, bit_size)
            n = v3
            return [self._decode(struct.unpack_from('<I', self.pallet[f], (idx * n + k) * 4)[0], kind)
                    for k in range(n)]
        raise ValueError(f'field {f}: unknown storage type {st}')

    def _decode(self, raw, kind, at=None, global_rec=None, total_records=None, string_base=None, rec_off=None):
        if kind == 'f':
            return struct.unpack('<f', struct.pack('<I', raw))[0]
        if kind == 'i':
            return raw - (1 << 32) if raw & 0x80000000 else raw
        if kind == 's':
            if raw == 0 or at is None:
                return ''
            # String offsets are relative to the field's own position in the
            # concatenation of every section's records, followed by every string table.
            field_pos = global_rec * self.record_size + (at - rec_off)
            pos = field_pos + raw - total_records * self.record_size
            return self._string_at(pos)
        return raw

    def _string_at(self, pos):
        # map a position in the concatenated string tables to the file
        base = 0
        for sec in self.sections:
            size = sec['string_table_size']
            if pos < base + size:
                start = sec['file_offset'] + sec['record_count'] * self.record_size + (pos - base)
                end = self.data.index(b'\0', start)
                return self.data[start:end].decode('utf-8', 'replace')
            base += size
        return ''

    def resolve_common(self, rid, values):
        """Fill in common-data placeholders for a row."""
        for f, v in enumerate(values):
            if isinstance(v, tuple) and v and v[0] == 'common':
                values[f] = self.common[f].get(rid, self.storage[f][4])
        return values


# Field layouts we know, keyed by table name: (field names, type codes).
LAYOUTS = {
    # Map table as found in WOWSTATIC_1_60_1 (WoW Forever). Field order worked out
    # against known WDT FileDataIDs; Unk23/Unk24 are always 0 so far.
    'Map': (
        ['Directory', 'MapName', 'MapDescription0', 'MapDescription1', 'PvpShortDescription',
         'PvpLongDescription', 'Corpse', 'MapType', 'InstanceType', 'ExpansionID',
         'AreaTableID', 'LoadingScreenID', 'TimeOfDayOverride', 'ParentMapID',
         'CosmeticParentMapID', 'TimeOffset', 'MinimapIconScale', 'CorpseMapID',
         'MaxPlayers', 'WindSettingsID', 'ZmpFileDataID', 'WdtFileDataID',
         'NavigationMaxDistance', 'Unk23', 'Unk24', 'Flags'],
        'ssssssfuuuuuiiiufiiuuuuuuu',
    ),
}


def table(data, name):
    """Return a list of dicts for a known table."""
    names, kinds = LAYOUTS[name]
    t = DB2(data)
    out = []
    for rid, values in t.rows(kinds):
        values = t.resolve_common(rid, values)
        row = dict(zip(names, values))
        row['ID'] = rid
        out.append(row)
    return out
