<?php
$base = 'http://doats.net/tiles/built';
$base = 'http://doats.net/tiles/crushed';
#$base = 'http://iamcal-misc.s3.amazonaws.com/wow-tiles';
#$base = 'https://cdn.iamcal.com/wow-tiles';
$base = 'https://cdn.iamcal.com/mapcraft/v2';
$base_mop = 'https://cdn.iamcal.com/mapcraft/mopv1';


	# map config

	$hash = array(
		'_'			=> array($base_mop.'/azeroth/', 1.3, 1.1, '#001D29', array(3,3, 6,6, 12,12, 24,24, 48,48, 85,69)),
		'outland'		=> array($base.'/outland/', 0.7, 0.7, '#000000', array(2,2, 4,4, 8,8, 16,16, 22,22)),
		'vashjir'		=> array($base.'/vashjir/', 0.7, 0.7, '#575357', array(2,2, 4,4, 8,8, 10,9)),
		'deepholm'		=> array($base.'/deepholm/', 0.7, 0.7, '#2E2D36', array(2,2, 4,4, 6,6)),

		'warsong-gulch'		=> array($base.'/bg_wsg/', 0.7, 0.9, '#F7F3F7', array(2,2, 3,3)),
		'arathi-basin'		=> array($base.'/bg_ab/', 1.1, 1, '#414318', array(2,2, 4,4)),
		'alterac-valley'	=> array($base.'/bg_av/', 0.75, 1.25, '#8FB0C9', array(2,3, 3,5)),
		'eye-of-the-storm'	=> array($base.'/bg_eots/', 0.5, 1, '#000000', array(2,2, 3,4)),
		'strand-of-the-ancients'=> array($base.'/bg_sota/', 1.1, 2.2, '#052431', array(2,4, 4,7)),
		'isle-of-conquest'	=> array($base.'/bg_ioc/', 0.6, 0.6, '#1E395D', array(2,2, 4,4, 7,6)),
		'battle-for-gilneas'	=> array($base.'/bg_bfg/', 1, 0.9, '#000C18', array(2,2, 4,3)),
		'twin-peaks'		=> array($base.'/bg_tp/', 0.8, 0.8, '#8E8175', array(2,2, 3,3)),

		# dungeons

		'ragefire-chasm'	=> array($base.'/inst_rfc/', 0.7, 1, '#000000', array(2,3, 4,5)),
		'deadmines'		=> array($base.'/inst_vc/', 0.9, 1.05, '#000000', array(3,3, 5,5)),
		'wailing-caverns'	=> array($base.'/inst_wc/', 0.85, 0.6, '#000000', array(3,2, 6,4, 9,5)),
		'shadowfang-keep'	=> array($base.'/inst_sfk/', 1.4, 0.7, '#000000', array(3,2)),
		'blackfathom-deeps'	=> array($base.'/inst_bfd/', 0.9, 0.8, '#000000', array(2,2, 4,4, 8,7)),
		'stockade'		=> array($base.'/inst_stocks/', 1.15, 0.8, '#000000', array(3,3)),
		'gnomeregan'		=> array($base.'/inst_gnomer/', 0.85, 0.7, '#000000', array(2,2, 4,4, 8,7)),
		'scarlet-monastery'	=> array($base.'/inst_sm/', 0.95, 0.8, '#ffffff', array(2,2, 4,4, 8,7)),
		'razorfen-kraul'	=> array($base.'/inst_rfk/', 1.1, 1.25, '#000000', array(3,3, 5,5)),
		'maraudon'		=> array($base.'/inst_mara/', 1.33, 1.36, '#000000', array(3,3, 6,6, 12,12)),
		'uldaman'		=> array($base.'/inst_ulda/', 1.3, 1.1, '#000000', array(3,3, 6,5)),
		'dire-maul'		=> array($base.'/inst_dm/', 0.9, 0.6, '#000000', array(2,2, 4,4, 8,8, 15,11)),
		'scholomance'		=> array($base.'/inst_scholo/', 0.7, 0.37, '#000000', array(2,1, 4,2, 7,4)),
		'razorfen-downs'	=> array($base.'/inst_rfd/', 1.55, 0.8, '#000000', array(3,2, 6,4)),
		'stratholme'		=> array($base.'/inst_strat/', 0.85, 0.75, '#000000', array(2,2, 4,4, 8,7)),
		'zul-farrak'		=> array($base.'/inst_zf/', 1.15, 1.54, '#D0C1B5', array(3,3)),
		'blackrock-depths'	=> array($base.'/inst_brd/', 1.1, 1.2, '#000000', array(3,3, 6,6, 10,11)),
		'sunken-temple'		=> array($base.'/inst_st/', 1.2, 1.1, '#000000', array(3,3, 5,5)),
		'lower-blackrock-spire'	=> array($base.'/inst_lbrs/', 1.3, 0.6, '#000000', array(3,2, 6,3)),
		'upper-blackrock-spire'	=> array($base.'/inst_ubrs/', 1.05, 0.5, '#000000', array(3,2, 5,3)),

		'hellfire-ramparts'	=> array($base.'/inst_ramps/', 0.65, 0.35, '#AD5942', array(2,1, 4,2, 7,4)),
		'blood-furnace'		=> array($base.'/inst_bf/', 0.8, 1.1, '#000000', array(3,3, 5,5)),
		'shattered-halls'	=> array($base.'/inst_sh/', 0.9, 1.2, '#000000', array(3,3, 5,5)),
		'slave-pens'		=> array($base.'/inst_sp/', 0.8, 0.5, '#000000', array(2,2, 4,4, 8,5)),
		'underbog'		=> array($base.'/inst_ub/', 0.7, 0.6, '#000000', array(2,2, 4,4, 7,5)),
		'steamvault'		=> array($base.'/inst_sv/', 1.2, 1.1, '#000000', array(3,3, 6,5)),
		'mana-tombs'		=> array($base.'/inst_mt/', 0.65, 0.9, '#000000', array(2,3, 4,5)),
		'auchenai-crypts'	=> array($base.'/inst_ac/', 0.9, 0.9, '#000000', array(3,3, 5,5)),
		'sethekk-halls'		=> array($base.'/inst_seth/', 0.85, 0.95, '#000000', array(2,2, 4,4)),
		'shadow-labyrinth'	=> array($base.'/inst_slabs/', 1.2, 1.1, '#000000', array(3,3, 6,6)),
		'durnholde-keep'	=> array($base.'/inst_hillsbrad/', 0.75, 0.75, '#F7F3F7', array(2,2, 4,4, 6,6)),
		'black-morass'		=> array($base.'/inst_bm/', 1.65, 1.5, '#453B25', array(3,3)),
		'mechanar'		=> array($base.'/inst_mech/', 0.8, 0.9, '#000000', array(2,2, 4,4)),
		'botanica'		=> array($base.'/inst_bot/', 0.7, 0.5, '#000000', array(2,2, 4,4, 7,5)),
		'arcatraz'		=> array($base.'/inst_arc/', 1.1, 1.15, '#000000', array(3,3, 6,6)),
		'magisters-terrace'	=> array($base.'/inst_mgt/', 0.72, 0.3, '#335254', array(2,1, 4,2, 7,3)),

		'utgarde-keep'		=> array($base.'/inst_uk/', 0.6, 0.7, '#000000', array(2,2, 4,4, 5,7)),
		'nexus'			=> array($base.'/inst_nexus/', 0.8, 0.7, '#000000', array(2,2, 4,4, 8,6)),
		'old-kingdom'		=> array($base.'/inst_ok/', 1.6, 1.0, '#424542', array(3,2)),
		'azjol-nerub'		=> array($base.'/inst_an/', 1.15, 0.45, '#000000', array(3,2, 6,4, 10,5)),
		'drak-tharon-keep'	=> array($base.'/inst_dtk/', 1.25, 0.75, '#000000', array(3,2, 6,4)),
		'violet-hold'		=> array($base.'/inst_vh/', 0.9, 0.7, '#000000', array(2,2)),
		'gundrak'		=> array($base.'/inst_gun/', 0.9, 1.0, '#000000', array(3,3, 5,5)),
		'halls-of-stone'	=> array($base.'/inst_hos/', 0.9, 0.8, '#000000', array(2,2, 4,4, 8,7)),
		'halls-of-lightning'	=> array($base.'/inst_hol/', 0.8, 0.5, '#000000', array(2,2, 4,4, 7,5)),
		'oculus'		=> array($base.'/inst_oculus/', 1.0, 1.0, '#163454', array(2,2, 4,4)),
		'culling-of-stratholme'	=> array($base.'/inst_cos/', 0.6, 0.8, '#000000', array(2,2, 4,4, 6,7)),
		'utgarde-pinnacle'	=> array($base.'/inst_up/', 0.7, 0.8, '#000000', array(3,2, 5,4)),
		'trial-of-the-champion'	=> array($base.'/inst_toc/', 0.55, 0.48, '#000000', array(2,1)),
		'forge-of-souls'	=> array($base.'/inst_fos/', 0.8, 0.5, '#000000', array(2,2, 4,4, 7,5)),
		'pit-of-saron'		=> array($base.'/inst_pos/', 1.45, 1.52, '#151A21', array(3,3)),
		'halls-of-reflection'	=> array($base.'/inst_hor/', 0.9, 0.8, '#000000', array(2,2, 4,4, 7,8)),

		'throne-of-the-tides'	=> array($base.'/inst_tot/', 0.6, 1.18, '#310000', array(2,3, 4,6, 5,11)),
		'blackrock-caverns'	=> array($base.'/inst_brc/', 0.95, 0.65, '#000000', array(2,2, 4,4, 8,7)),
		'stonecore'		=> array($base.'/inst_sc/', 0.95, 0.8, '#000000', array(3,2, 6,4, 9,8)),
		'vortex-pinnacle'	=> array($base.'/inst_vp/', 0.9, 0.7, '#310000', array(2,2, 4,3)),
		'lost-city'		=> array($base.'/inst_lc/', 1.5, 1.5, '#ffffff', array(3,3)),
		'halls-of-origination'	=> array($base.'/inst_hoo/', 1.3, 1.4, '#000000', array(3,3, 6,6, 11,12)),
		'grim-batol'		=> array($base.'/inst_gb/', 0.8, 0.75, '#000000', array(2,2, 4,4, 7,7)),
		'zul-aman'		=> array($base.'/inst_za/', 1.0, 0.8, '#2D2A21', array(2,2)),
		'zul-gurub'		=> array($base.'/inst_zg/', 1.05, 1.3, '#ffffff', array(3,3)),
		'end-time'		=> array($base.'/inst_et/', 1.5, 1.25, '#443C3C', array(3,3, 6,5)),
		'well-of-eternity'	=> array($base.'/inst_woe/', 1.0, 0.75, '#634929', array(2,2, 4,3)),
		'hour-of-twilight'	=> array($base.'/inst_hot/', 0.75, 1.0, '#E4F0F4', array(2,2, 3,4)),


		# raids

		'molten-core'		=> array($base.'/raid_mc/', 0.95, 0.8, '#000000', array(2,2, 4,4, 8,8)),
		'blackwing-lair'	=> array($base.'/raid_bwl/', 0.75, 0.38, '#000000', array(2,1, 4,2, 7,4)),
		'aq-ruins'		=> array($base.'/inst_aq20/', 0.85, 1.3, '#655339', array(2,3, 4,5)),
		'aq-temple'		=> array($base.'/raid_aq40/', 0.85, 0.6, '#000000', array(2,2, 4,4, 8,8, 15,11)),

		'karazhan'		=> array($base.'/raid_kara/', 0.63, 0.43, '#000000', array(2,1, 4,2, 8,4, 13,8)),
		'gruul'			=> array($base.'/raid_gruul/', 0.9, 0.65, '#000000', array(3,2, 5,3)),
		'magtheridon'		=> array($base.'/raid_mag/', 0.4, 0.7, '#000000', array(2,2, 3,4)),
		'serpentshrine-cavern'	=> array($base.'/raid_ssc/', 1.2, 0.9, '#000000', array(3,3, 6,6, 11,9)),
		'the-eye'		=> array($base.'/raid_tk/', 0.98, 1.2, '#000000', array(2,3, 4,6, 8,9)),
		'mount-hyjal'		=> array($base.'/inst_bmh/', 0.75, 0.65, '#F7F3F7', array(2,2, 4,4, 6,5)),
		'black-temple'		=> array($base.'/raid_bt/', 0.8, 0.85, '#000000', array(2,2, 4,4, 8,8, 13,15)),
		'sunwell'		=> array($base.'/raid_sunwell/', 1.0, 0.7, '#001D29', array(2,3, 4,6, 8,9)),

		'naxxramas'		=> array($base.'/raid_naxx/', 0.7, 0.55, '#000000', array(2,2, 4,4, 8,8, 13,10)),
		'obsidian-sanctum'	=> array($base.'/raid_os/', 1.0, 0.95, '#1E1C1E', array(2,2)),
		'vault-of-archavon'	=> array($base.'/raid_voa/', 0.5, 0.8, '#000000', array(2,2, 4,4, 5,7)),
		'eye-of-eternity'	=> array($base.'/raid_eoe/', 0.55, 0.57, '#000000', array(1,1)),
		'ulduar'		=> array($base.'/raid_ulduar/', 1.15, 1.05, '#000000', array(3,3, 6,6, 12,12, 18,17)),
		'trial-of-the-crusader'	=> array($base.'/raid_toc/', 0.55, 0.85, '#000000', array(2,2, 4,4, 5,8)),
		'onyxia'		=> array($base.'/raid_ony/', 0.65, 0.55, '#000000', array(2,2, 4,3)),
		'ruby-sanctum'		=> array($base.'/raid_rs/', 1.0, 1.0, '#392E39', array(2,2)),
		'icecrown-citadel'	=> array($base.'/raid_icc/', 1.2, 0.8, '#000000', array(3,2, 6,4, 10,7)),

		'baradin-hold'		=> array($base.'/raid_bh/', 1.15, 0.8, '#000000', array(3,2, 6,4)),
		'bastion-of-twilight'	=> array($base.'/raid_bot/', 0.4, 0.8, '#000000', array(1,2, 2,4, 4,8, 8,13)),
		'throne-of-four-winds'	=> array($base.'/raid_tofw/', 1.45, 1.1, '#310000', array(3,3)),
		'blackwing-descent'	=> array($base.'/raid_bwd/', 0.8, 0.9, '#000000', array(2,3, 4,6, 8,9)),
		'firelands'		=> array($base.'/raid_fl/', 1.0, 0.71, '#310000', array(3,2, 6,4, 9,8)),
		'dragon-soul'		=> array($base.'/raid_ds/', 0.8, 0.7, '#000000', array(2,2, 4,4, 7,6)),


		# world misc

		'undercity'		=> array($base.'/misc_undercity/', 1.5, 1.55, '#000000', array(3,3, 6,6)),
		'ironforge'		=> array($base.'/misc_if/', 1.22, 1.25, '#000000', array(3,3, 6,6)),
		'exodar'		=> array($base.'/misc_exodar/', 0.7, 0.6, '#000000', array(2,2, 4,4, 7,6)),
		'subway'		=> array($base.'/misc_subway/', 1.25, 0.2, '#000000', array(3,1, 6,2, 12,4, 21,5)),
		'caverns-of-time'	=> array($base.'/misc_cot/', 1.3, 0.8, '#000000', array(3,2, 6,4, 11,7)),
		'dalaran'		=> array($base.'/misc_dal/', 1.2, 1.6, '#000000', array(3,3, 5,6)),
		'darkmoon-faire'	=> array($base.'/misc_dmf/', 1.1, 1.27, '#1E395D', array(2,3, 4,5)),
		'firelands-dailies'	=> array($base.'/misc_fl/', 1.12, 0.9, '#310000', array(2,2, 4,4, 8,6)),

		'cata_azeroth'		=> array($base.'/azeroth/', 1.3, 0.9, '#001D29', array(3,2, 6,4, 12,8, 24,16, 48,32, 85,60)),
	);


	$map = $_GET['m'] ?? '';

	if (!isset($hash[$map])) $map = '_';

	# the sidebar: sections of [slug, name, tag]
	$sections = array(
		'World' => array(
			array('_', 'Azeroth'),
			array('outland', 'Outland'),
			array('vashjir', "Vash'jir"),
			array('deepholm', 'Deepholm'),
		),
		'Cities &amp; More' => array(
			array('undercity', 'Undercity'),
			array('ironforge', 'Ironforge'),
			array('exodar', 'The Exodar'),
			array('subway', 'SW / IF Subway'),
			array('caverns-of-time', 'Caverns of Time'),
			array('dalaran', 'Dalaran'),
			array('darkmoon-faire', 'Darkmoon Faire Isle'),
			array('firelands-dailies', 'Firelands Dailies'),
		),
		'Battlegrounds' => array(
			array('warsong-gulch', 'Warsong Gulch', 'Classic'),
			array('arathi-basin', 'Arathi Basin', 'Classic'),
			array('alterac-valley', 'Alterac Valley', 'Classic'),
			array('eye-of-the-storm', 'Eye of the Storm', 'TBC'),
			array('strand-of-the-ancients', 'Strand of the Ancients', 'Wrath'),
			array('isle-of-conquest', 'Isle of Conquest', 'Wrath'),
			array('battle-for-gilneas', 'Battle for Gilneas', 'Cata'),
			array('twin-peaks', 'Twin Peaks', 'Cata'),
		),
		'Classic Dungeons' => array(
			array('ragefire-chasm', 'Ragefire Chasm'),
			array('deadmines', 'Deadmines'),
			array('wailing-caverns', 'Wailing Caverns'),
			array('shadowfang-keep', 'Shadowfang Keep'),
			array('blackfathom-deeps', 'Blackfathom Deeps'),
			array('stockade', 'The Stockade'),
			array('gnomeregan', 'Gnomeregan'),
			array('scarlet-monastery', 'Scarlet Monastery'),
			array('razorfen-kraul', 'Razorfen Kraul'),
			array('maraudon', 'Maraudon'),
			array('uldaman', 'Uldaman'),
			array('dire-maul', 'Dire Maul'),
			array('scholomance', 'Scholomance'),
			array('razorfen-downs', 'Razorfen Downs'),
			array('stratholme', 'Stratholme'),
			array('zul-farrak', "Zul'Farrak"),
			array('blackrock-depths', 'Blackrock Depths'),
			array('sunken-temple', "Temple of Atal'Hakkar"),
			array('lower-blackrock-spire', 'Lower Blackrock Spire'),
			array('upper-blackrock-spire', 'Upper Blackrock Spire'),
		),
		'Burning Crusade Dungeons' => array(
			array('hellfire-ramparts', 'Hellfire Ramparts'),
			array('blood-furnace', 'The Blood Furnace'),
			array('shattered-halls', 'Shattered Halls'),
			array('slave-pens', 'Slave Pens'),
			array('underbog', 'The Underbog'),
			array('steamvault', 'The Steamvault'),
			array('mana-tombs', 'Mana-Tombs'),
			array('auchenai-crypts', 'Auchenai Crypts'),
			array('sethekk-halls', 'Sethekk Halls'),
			array('shadow-labyrinth', 'Shadow Labyrinth'),
			array('durnholde-keep', 'Durnholde Keep'),
			array('black-morass', 'Black Morass'),
			array('mechanar', 'The Mechanar'),
			array('botanica', 'The Botanica'),
			array('arcatraz', 'The Arcatraz'),
			array('magisters-terrace', "Magisters' Terrace"),
		),
		'Wrath Dungeons' => array(
			array('utgarde-keep', 'Utgarde Keep'),
			array('nexus', 'The Nexus'),
			array('old-kingdom', "Ahn'kahet: The Old Kingdom"),
			array('azjol-nerub', 'Azjol-Nerub'),
			array('drak-tharon-keep', "Drak'Tharon Keep"),
			array('violet-hold', 'The Violet Hold'),
			array('gundrak', 'Gundrak'),
			array('halls-of-stone', 'Halls of Stone'),
			array('halls-of-lightning', 'Halls of Lightning'),
			array('oculus', 'The Oculus'),
			array('culling-of-stratholme', 'Culling of Stratholme'),
			array('utgarde-pinnacle', 'Utgarde Pinnacle'),
			array('trial-of-the-champion', 'Trial of the Champion'),
			array('forge-of-souls', 'Forge of Souls'),
			array('pit-of-saron', 'Pit of Saron'),
			array('halls-of-reflection', 'Halls of Reflection'),
		),
		'Cataclysm Dungeons' => array(
			array('throne-of-the-tides', 'Throne of the Tides'),
			array('blackrock-caverns', 'Blackrock Caverns'),
			array('stonecore', 'The Stonecore'),
			array('vortex-pinnacle', 'Vortex Pinnacle'),
			array('lost-city', "Lost City of the Tol'vir"),
			array('halls-of-origination', 'Halls of Origination'),
			array('grim-batol', 'Grim Batol'),
			array('zul-aman', "Zul'Aman"),
			array('zul-gurub', "Zul'Gurub"),
			array('end-time', 'End Time'),
			array('well-of-eternity', 'Well of Eternity'),
			array('hour-of-twilight', 'Hour of Twilight'),
		),
		'Classic Raids' => array(
			array('molten-core', 'Molten Core'),
			array('blackwing-lair', 'Blackwing Lair'),
			array('aq-ruins', "Ruins of Ahn'Qiraj"),
			array('aq-temple', "Temple of Ahn'Qiraj"),
		),
		'Burning Crusade Raids' => array(
			array('karazhan', 'Karazhan'),
			array('gruul', "Gruul's Lair"),
			array('magtheridon', "Magtheridon's Lair"),
			array('serpentshrine-cavern', 'Serpentshrine Cavern'),
			array('the-eye', 'The Eye'),
			array('mount-hyjal', 'Battle for Mount Hyjal'),
			array('black-temple', 'Black Temple'),
			array('sunwell', 'Sunwell Plateau'),
		),
		'Wrath Raids' => array(
			array('naxxramas', 'Naxxramas'),
			array('obsidian-sanctum', 'Obsidian Sanctum'),
			array('vault-of-archavon', 'Vault of Archavon'),
			array('eye-of-eternity', 'The Eye of Eternity'),
			array('ulduar', 'Ulduar'),
			array('trial-of-the-crusader', 'Trial of the Crusader'),
			array('onyxia', "Onyxia's Lair"),
			array('ruby-sanctum', 'Ruby Sanctum'),
			array('icecrown-citadel', 'Icecrown Citadel'),
		),
		'Cataclysm Raids' => array(
			array('baradin-hold', 'Baradin Hold'),
			array('bastion-of-twilight', 'Bastion of Twilight'),
			array('throne-of-four-winds', 'Throne of the Four Winds'),
			array('blackwing-descent', 'Blackwing Descent'),
			array('firelands', 'Firelands'),
			array('dragon-soul', 'Dragon Soul'),
		),
	);

	$current_name = '';
	foreach ($sections as $entries){
		foreach ($entries as $e){
			if ($e[0] == $map) $current_name = $e[1];
		}
	}

	function h($s){ return htmlspecialchars($s, ENT_QUOTES); }

	# every map's tile settings, for the viewer to switch between without a reload
	function layers_obj($p){
		$num = (count($p) / 2) - 1;
		$out = array();
		for ($i = $num; $i >= 0; $i--){
			$a = ($num - $i) * 2;
			$out[$i] = array($p[$a], $p[$a + 1]);
		}
		return (object) $out;
	}
	$names = array();
	foreach ($sections as $entries){
		foreach ($entries as $e) $names[$e[0]] = $e[1];
	}
	$all = array();
	foreach ($hash as $k => $d){
		$all[$k] = array(
			'stem'		=> $d[0],
			'center'	=> array($d[2], $d[1]),
			'bgcolor'	=> $d[3],
			'layers'	=> layers_obj($d[4]),
			'name'		=> $names[$k] ?? '',
		);
	}
?>
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title><?=$current_name ? h($current_name).' - ' : ''?>World of MapCraft</title>
<link rel="stylesheet" href="/retail/lib/leaflet/leaflet.css">
<link rel="stylesheet" href="/retail/viewer.css?v=2">
<script src="/retail/lib/leaflet/leaflet.js"></script>
<script src="/retail/map.js?v=6"></script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-25SXS0KSWM"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());

  gtag('config', 'G-25SXS0KSWM');
</script>
<script>
var MAPS = <?=json_encode($all, JSON_UNESCAPED_SLASHES)?>;
var CURRENT = <?=json_encode($map)?>;

</script>
</head>
<body>
<header>
	<button id="toggle" aria-label="Show map list" aria-expanded="false">&#9776;</button>
	<h1><a href="/"><img src="/retail/img/logo.webp?v=1" alt="World of MapCraft" width="600" height="236"></a> <a class="edition" href="/retail/">Retail</a></h1>
	<div id="current"><?php if ($current_name){ ?><b><?=h($current_name)?></b><?php } ?></div>
</header>
<nav id="sidebar">
	<input id="filter" type="search" placeholder="Find a map&hellip;" autocomplete="off">
	<div id="list">
<?php foreach ($sections as $title => $entries){ ?>
		<section>
			<h2><?=$title?></h2>
<?php foreach ($entries as $e){
	$url = $e[0] == '_' ? '/retail/' : "/retail/{$e[0]}/";
	$cls = $e[0] == $map ? ' class="active"' : '';
	$tag = isset($e[2]) ? '<small>'.h($e[2]).'</small>' : '';
?>
			<a href="<?=$url?>"<?=$cls?> data-slug="<?=h($e[0])?>" data-search="<?=h(strtolower($e[1]))?>"><span><?=h($e[1])?></span><?=$tag?></a>
<?php } ?>
		</section>
<?php } ?>
	</div>
</nav>
<main id="map"></main>
<p class="credit">Textures &copy; Blizzard Entertainment. <a href="https://github.com/iamcal/World-of-MapCraft">Source</a></p>
</body>
</html>
