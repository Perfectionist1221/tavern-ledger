pub(crate) mod buddies;
pub(crate) mod hero_powers;
pub(crate) mod minions;
pub(crate) mod quest_rewards;
pub(crate) mod spells_enchantments;
pub(crate) mod trinkets;

use crate::{
    Avenge, BattlecryEffect, CombatStatDoubler, Deathrattle, EternalKnight, InHandStartOfCombat,
    OnAllyStatGainEffect, OnBattlecryEffect, OnBloodGemEffect, OnFriendlyAttackEffect,
    OnFriendlyDeathEffect, OnFriendlyKillEffect, OnFriendlyTauntAttackedEffect, OnHandAddEffect,
    OnLoseShieldEffect, OnRebornEffect, OnSelfKillEffect, OnSummonEffect, OnTakeDamageEffect,
    OnTavernSpellEffect, RallyEffect, SanlaynScribe, StartOfCombat, StartOfCombatRule, Tribe,
};

pub(crate) use spells_enchantments::INVULNERABILITY;

pub(crate) fn non_minion_implemented(card_id: &str) -> bool {
    trinkets::is_implemented(card_id)
        || hero_powers::is_implemented(card_id)
        || quest_rewards::is_implemented(card_id)
        || spells_enchantments::is_implemented(card_id)
}

pub(crate) fn start_of_combat(
    card_id: &str,
    script_num_1: Option<i64>,
    script_num_2: Option<i64>,
) -> Option<StartOfCombat> {
    minions::start_of_combat(card_id, script_num_1, script_num_2)
        .or_else(|| buddies::start_of_combat(card_id, script_num_1, script_num_2))
}

pub(crate) fn start_of_combat_rule(card_id: &str) -> Option<StartOfCombatRule> {
    minions::start_of_combat_rule(card_id).or_else(|| buddies::start_of_combat_rule(card_id))
}

pub(crate) fn start_of_combat_rule_with_tags(
    card_id: &str,
    script_num_1: Option<i64>,
    script_num_2: Option<i64>,
) -> Option<StartOfCombatRule> {
    if matches!(card_id, "BG31_810" | "BG31_810_G") {
        let base = if card_id.ends_with("_G") { 8 } else { 4 };
        let stat = |raw: Option<i64>| {
            raw.filter(|&v| v > 0)
                .map_or(base, |v| u16::try_from(v).unwrap_or(u16::MAX))
        };
        return Some(StartOfCombatRule::BuffTribe {
            tribe: Tribe::Elemental,
            attack: stat(script_num_1),
            health: stat(script_num_2),
            other_only: true,
        });
    }
    // bgsim patch: Fire-forged Evoker's buff grows with every Tavern spell; the entity's
    // TAG_SCRIPT_DATA_NUM_1/2 hold the current value (see PATCHES.md).
    if matches!(card_id, "BG32_822" | "BG32_822_G") {
        let base = if card_id.ends_with("_G") { 4 } else { 2 };
        let stat = |raw: Option<i64>| {
            raw.filter(|&v| v > 0)
                .map_or(base, |v| u16::try_from(v).unwrap_or(u16::MAX))
        };
        return Some(StartOfCombatRule::BuffTribe {
            tribe: Tribe::Dragon,
            attack: stat(script_num_1),
            health: stat(script_num_2),
            other_only: false,
        });
    }
    if matches!(card_id, "BG34_Giant_675" | "BG34_Giant_675_G") {
        let stat = |raw: Option<i64>| {
            raw.filter(|&v| v > 0)
                .map_or(0, |v| u16::try_from(v).unwrap_or(u16::MAX))
        };
        return Some(StartOfCombatRule::BuffSelf {
            attack: stat(script_num_1),
            health: stat(script_num_2),
        });
    }
    start_of_combat_rule(card_id)
}

pub(crate) fn has_start_of_combat(card_id: &str) -> bool {
    start_of_combat(card_id, None, None).is_some()
        || start_of_combat_rule(card_id).is_some()
        || in_hand_soc(card_id).is_some()
}

pub(crate) fn rally(card_id: &str) -> Option<RallyEffect> {
    minions::rally(card_id).or_else(|| buddies::rally(card_id))
}

pub(crate) fn rally_with_tags(
    card_id: &str,
    script_num_1: Option<i64>,
    script_num_2: Option<i64>,
) -> Option<RallyEffect> {
    minions::rally_with_tags(card_id, script_num_1, script_num_2)
        .or_else(|| buddies::rally(card_id))
}

/// Fixed on-death effects evaluated from the observed board at the first attack.
pub(crate) fn deathrattle(card_id: &str) -> Option<Deathrattle> {
    minions::deathrattle(card_id)
        .or_else(|| buddies::deathrattle(card_id))
        .or_else(|| hero_powers::token_deathrattle(card_id))
        .or_else(|| recruit_only_deathrattle(card_id))
}

/// bgsim patch: a Deathrattle whose effect only matters in the Recruit phase ("Get a Seafood
/// Stew", "Gain 1 Gold next turn") still triggers in combat: Titus repeats it, "after you trigger
/// a Deathrattle" effects count it, and a card it gets fires "card added to hand" triggers. cinder
/// had no rule for these minions (a logged Deathrattle tag became a no-op, a copied one was
/// reported as unmodeled). The lists are this season's pool minions whose relevance is
/// `no_combat_effect` and whose card text has a Deathrattle (classified from the enUS text).
fn recruit_only_deathrattle(card_id: &str) -> Option<Deathrattle> {
    use crate::FriendlyDeathrattle::{GainHandCards, NoOp};
    let effect = match card_id {
        "BG26_148"
        | "BG26_ICC_027"
        | "BG26_LOOT_534"
        | "BG32_111"
        | "BG32_336"
        | "BG32_891"
        | "BG32_HERO_002_Buddy"
        | "BG33_111"
        | "BG33_809"
        | "BG33_821"
        | "BG34_633"
        | "BG34_682"
        | "BG34_694"
        | "BG34_Giant_204"
        | "BG34_Giant_582"
        | "BG34_Giant_584"
        | "BG34_PreMadeChamp_031"
        | "BG35_143"
        | "BG35_432"
        | "BG35_881"
        | "BG36_101"
        | "BG36_521"
        | "BG36_521_G"
        | "BG36_731"
        | "BG37_016"
        | "BG37_304"
        | "BG37_326_G"
        | "BG37_514"
        | "BG37_Giant_230"
        | "BG37_Giant_230_G"
        | "BG37_Giant_302"
        | "BG37_Giant_400"
        | "BG37_Giant_535"
        | "BG37_Giant_816"
        | "BG37_Giant_830"
        | "BGS_121"
        | "BG_LOE_012"
        | "TB_BaconShop_HERO_18_Buddy"
        | "TB_BaconShop_HERO_37_Buddy" => GainHandCards {
            count: std::num::NonZeroU8::new(1).unwrap(),
        },
        "BG26_148_G"
        | "BG26_ICC_065"
        | "BG32_111_G"
        | "BG32_336_G"
        | "BG32_891_G"
        | "BG32_HERO_002_Buddy_G"
        | "BG33_111_G"
        | "BG33_809_G"
        | "BG33_821_G"
        | "BG34_633_G"
        | "BG34_682_G"
        | "BG34_694_G"
        | "BG34_Giant_204_G"
        | "BG34_Giant_582_G"
        | "BG34_Giant_584_G"
        | "BG34_PreMadeChamp_031_G"
        | "BG35_143_G"
        | "BG35_432_G"
        | "BG35_881_G"
        | "BG36_101_G"
        | "BG36_731_G"
        | "BG37_016_G"
        | "BG37_304_G"
        | "BG37_326"
        | "BG37_514_G"
        | "BG37_Giant_302_G"
        | "BG37_Giant_400_G"
        | "BG37_Giant_535_G"
        | "BG37_Giant_816_G"
        | "BG37_Giant_830_G"
        | "TB_BaconShop_HERO_18_Buddy_G"
        | "TB_BaconShop_HERO_37_Buddy_G"
        | "TB_BaconUps_165" => GainHandCards {
            count: std::num::NonZeroU8::new(2).unwrap(),
        },
        "BG27_016"
        | "BG27_016_G"
        | "BG34_856"
        | "BG34_856_G"
        | "BG34_Giant_001"
        | "BG34_Giant_001_G"
        | "BG34_PreMadeChamp_067"
        | "BG34_PreMadeChamp_067_G"
        | "BG36_362"
        | "BG36_362_G"
        | "BG36_730"
        | "BGDUO31_207"
        | "BGDUO31_207_G"
        | "BGDUO_110"
        | "BGDUO_110_G"
        | "BGDUO_111"
        | "BGDUO_111_G"
        | "BG36_730_G" => NoOp,
        _ => return None,
    };
    Some(Deathrattle {
        count: 0,
        friendly_effect: Some(effect),
        ..Deathrattle::default()
    })
}

pub(crate) fn extra_deathrattles(card_id: &str) -> u8 {
    minions::extra_deathrattles(card_id).max(buddies::extra_deathrattles(card_id))
}

pub(crate) fn shield_dependent_taunt(card_id: &str) -> bool {
    minions::shield_dependent_taunt(card_id)
}

pub(crate) fn eternal_knight(
    card_id: &str,
    deaths: u32,
    undead_attack_bonus: u32,
) -> Option<EternalKnight> {
    minions::eternal_knight(card_id, deaths, undead_attack_bonus)
}

pub(crate) fn eternal_tycoon(
    card_id: &str,
    deaths: u32,
    undead_attack_bonus: u32,
) -> Option<Avenge> {
    minions::eternal_tycoon(card_id, deaths, undead_attack_bonus)
}

pub(crate) fn avenge(card_id: &str) -> Option<Avenge> {
    minions::avenge(card_id).or_else(|| buddies::avenge(card_id))
}

/// Cards whose triggered text only acts after the fight ends ("permanently keep ... gained in
/// combat"); their remaining combat part is keywords, which the log shows as tags.
pub(crate) fn trigger_after_combat_only(card_id: &str) -> bool {
    minions::trigger_after_combat_only(card_id)
        || buddies::trigger_after_combat_only(card_id)
        || hero_powers::trigger_after_combat_only(card_id)
}

pub(crate) fn triggered_divine_shield(card_id: &str, attack: i32) -> bool {
    minions::triggered_divine_shield(card_id, attack)
}

pub(crate) fn shield_at_6_attack(card_id: &str) -> bool {
    minions::shield_at_6_attack(card_id)
}

pub(crate) fn enchantment_deathrattle(card_id: &str) -> Option<Deathrattle> {
    spells_enchantments::enchantment_deathrattle(card_id)
}

pub(crate) fn on_reborn(card_id: &str) -> Option<OnRebornEffect> {
    minions::on_reborn(card_id).or_else(|| buddies::on_reborn(card_id))
}

pub(crate) fn on_summon(card_id: &str, script_num_2: Option<i64>) -> Option<OnSummonEffect> {
    minions::on_summon(card_id, script_num_2).or_else(|| buddies::on_summon(card_id, script_num_2))
}

pub(crate) fn on_summon_with_tags(
    card_id: &str,
    script_num_1: Option<i64>,
    script_num_2: Option<i64>,
) -> Option<OnSummonEffect> {
    minions::on_summon_with_tags(card_id, script_num_1, script_num_2)
        .or_else(|| buddies::on_summon(card_id, script_num_2))
}

pub(crate) fn on_friendly_attack(card_id: &str) -> Option<OnFriendlyAttackEffect> {
    minions::on_friendly_attack(card_id).or_else(|| buddies::on_friendly_attack(card_id))
}

pub(crate) fn on_friendly_death(card_id: &str) -> Option<OnFriendlyDeathEffect> {
    minions::on_friendly_death(card_id).or_else(|| buddies::on_friendly_death(card_id))
}

pub(crate) fn on_lose_shield(card_id: &str) -> Option<OnLoseShieldEffect> {
    minions::on_lose_shield(card_id).or_else(|| buddies::on_lose_shield(card_id))
}

pub(crate) fn on_take_damage(card_id: &str) -> Option<OnTakeDamageEffect> {
    minions::on_take_damage(card_id).or_else(|| buddies::on_take_damage(card_id))
}

pub(crate) fn on_friendly_kill(card_id: &str) -> Option<OnFriendlyKillEffect> {
    minions::on_friendly_kill(card_id).or_else(|| buddies::on_friendly_kill(card_id))
}

pub(crate) fn on_ally_stat_gain(card_id: &str) -> Option<OnAllyStatGainEffect> {
    minions::on_ally_stat_gain(card_id).or_else(|| buddies::on_ally_stat_gain(card_id))
}

pub(crate) fn on_friendly_taunt_attacked(card_id: &str) -> Option<OnFriendlyTauntAttackedEffect> {
    minions::on_friendly_taunt_attacked(card_id)
        .or_else(|| buddies::on_friendly_taunt_attacked(card_id))
}

pub(crate) fn on_card_added_to_hand(card_id: &str) -> Option<OnHandAddEffect> {
    minions::on_card_added_to_hand(card_id).or_else(|| buddies::on_card_added_to_hand(card_id))
}

pub(crate) fn on_battlecry_triggered(card_id: &str) -> Option<OnBattlecryEffect> {
    minions::on_battlecry_triggered(card_id).or_else(|| buddies::on_battlecry_triggered(card_id))
}

pub(crate) fn on_tavern_spell_cast(card_id: &str) -> Option<OnTavernSpellEffect> {
    minions::on_tavern_spell_cast(card_id)
}

pub(crate) fn on_self_kill(card_id: &str) -> Option<OnSelfKillEffect> {
    minions::on_self_kill(card_id)
}

pub(crate) fn combat_stat_doubler(card_id: &str) -> Option<CombatStatDoubler> {
    minions::combat_stat_doubler(card_id)
        .or_else(|| spells_enchantments::combat_stat_doubler(card_id))
}

pub(crate) fn tavern_spell_aura(card_id: &str) -> (u16, u16) {
    minions::tavern_spell_aura(card_id)
}

pub(crate) fn targeted_spell_extra_casts(card_id: &str) -> u8 {
    minions::targeted_spell_extra_casts(card_id)
}

pub(crate) fn tavern_spell_scaling(card_id: &str) -> Option<(u16, u16)> {
    minions::tavern_spell_scaling(card_id)
        .or_else(|| spells_enchantments::tavern_spell_scaling(card_id))
}

pub(crate) fn is_buddy(card_id: &str) -> bool {
    card_id.contains("_Buddy")
}

pub(crate) fn is_flighty_scout(card_id: &str) -> bool {
    matches!(card_id, "BG32_330" | "BG32_330_G")
}

pub(crate) fn is_brann(card_id: &str) -> bool {
    matches!(card_id, "BG_LOE_077" | "TB_BaconUps_045")
}

pub(crate) fn is_magnetic(card_id: &str) -> bool {
    matches!(
        card_id.strip_suffix("_G").unwrap_or(card_id),
        "BG26_146" | "BG26_147" | "BG35_341" | "BGDUO31_211" | "BG_BOT_911" | "BG_DEEP_015"
    )
}

pub(crate) fn enchantment_rally(card_id: &str) -> Option<RallyEffect> {
    spells_enchantments::enchantment_rally(card_id)
}

pub(crate) fn enchantment_start_of_combat_rule(card_id: &str) -> Option<StartOfCombatRule> {
    spells_enchantments::enchantment_start_of_combat_rule(card_id)
}

pub(crate) fn deathrattle_scaling(card_id: &str) -> Option<(u16, u16)> {
    minions::deathrattle_scaling(card_id)
        .or_else(|| buddies::deathrattle_scaling(card_id))
        .or_else(|| spells_enchantments::deathrattle_scaling(card_id))
}

pub(crate) fn untagged_cleave(card_id: &str) -> bool {
    minions::untagged_cleave(card_id)
}

pub(crate) fn immune_while_attacking(card_id: &str) -> bool {
    minions::immune_while_attacking(card_id)
        || buddies::immune_while_attacking(card_id)
        || hero_powers::token_immune_while_attacking(card_id)
}

pub(crate) fn excess_damage_cleave(card_id: &str) -> u8 {
    minions::excess_damage_cleave(card_id)
}

pub(crate) fn is_beetle(card_id: &str) -> bool {
    spells_enchantments::is_beetle(card_id)
}

pub(crate) fn on_blood_gem(card_id: &str) -> u8 {
    minions::on_blood_gem(card_id)
}

pub(crate) fn on_demon_damage(card_id: &str) -> u8 {
    minions::on_demon_damage(card_id)
}

pub(crate) fn fish_copies(card_id: &str) -> u8 {
    hero_powers::fish_copies(card_id)
}

pub(crate) fn is_whelp(card_id: &str, name_and_races: Option<(&str, &[String])>) -> bool {
    matches!(
        card_id,
        "BG22_HERO_305t"
            | "BG22_HERO_305t_G"
            | "BG24_300"
            | "BG24_300_G"
            | "BG33_924"
            | "BG33_924_G"
            | "BG34_402"
            | "BG34_402_G"
            | "BG34_630t"
            | "BG34_630_Gt"
            | "BG34_631"
            | "BG34_631_G"
            | "BG34_Giant_091"
            | "BG34_Giant_091_G"
    ) || name_and_races.is_some_and(|(name, races)| {
        races.iter().any(|race| race == "DRAGON")
            && name.contains("Whelp")
            && !name.contains("Smuggler")
            && !matches!(card_id, "BG22_HERO_305_Buddy" | "BG22_HERO_305_Buddy_G")
    })
}

pub(crate) fn is_sky_pirate(card_id: &str, name: Option<&str>) -> bool {
    matches!(card_id, "BGS_061t" | "TB_BaconUps_141t") || name == Some("Sky Pirate")
}

pub(crate) fn is_fishbait(card_id: &str, name: Option<&str>) -> bool {
    matches!(card_id, "BG36_205" | "BG36_205_G") || name == Some("Fishbait")
}

pub(crate) fn cannot_be_salvaged(card_id: &str) -> bool {
    matches!(card_id, "BG31_999" | "BG31_999_G")
}

pub(crate) fn is_scrapsmith(card_id: &str) -> bool {
    matches!(card_id, "BG24_707" | "BG24_707_G")
}

pub(crate) fn is_automaton(card_id: &str) -> bool {
    matches!(card_id, "BG_TTN_401" | "BG_TTN_401_G")
}

pub(crate) fn is_volumizer(card_id: &str) -> bool {
    matches!(
        card_id,
        "BG34_170t" | "BG34_170t_G" | "BG34_170t2" | "BG34_170t2_G" | "BG34_170t3" | "BG34_170t3_G"
    )
}

pub(crate) fn has_battlecry(catalog_has_battlecry: bool, entity_has_battlecry: bool) -> bool {
    catalog_has_battlecry || entity_has_battlecry
}

pub(crate) fn battlecry_extra_triggers(card_id: &str) -> u8 {
    minions::battlecry_extra_triggers(card_id)
}

pub(crate) fn spell_extra_casts(card_id: &str) -> u8 {
    minions::spell_extra_casts(card_id)
}

pub(crate) fn sanlayn_scribe(card_id: &str, deaths: u32) -> Option<SanlaynScribe> {
    minions::sanlayn_scribe(card_id, deaths)
}

pub(crate) fn on_blood_gem_effect(card_id: &str) -> Option<OnBloodGemEffect> {
    minions::on_blood_gem_effect(card_id)
}

pub(crate) fn battlecry_effect(card_id: &str) -> Option<BattlecryEffect> {
    minions::battlecry_effect(card_id)
}

pub(crate) fn in_hand_soc(card_id: &str) -> Option<InHandStartOfCombat> {
    minions::in_hand_soc(card_id)
}
