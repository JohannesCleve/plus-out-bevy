use std::ops::RangeInclusive;

/// How many boards make up one tier.
pub const BOARDS_PER_TIER: u32 = 15;

/// The names of the first ten tiers, from calm to intense.
const NAMES: [&str; 10] = [
    "TIDE", "DEEP", "DUSK", "SLATE", "MOON", "PLUM", "WINE", "JADE", "VOID", "AURORA",
];

/// A group of fifteen boards in a row. Each tier is a little harder than
/// the one before, and entering a new one is a milestone.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Tier {
    /// Counts from 0.
    pub index: u32,
}

impl Tier {
    /// The tier that holds board `number`. Board 0 counts as the first tier.
    pub fn for_board(number: u32) -> Tier {
        Tier {
            index: number.saturating_sub(1) / BOARDS_PER_TIER,
        }
    }

    /// Counts from 1, as the player sees it.
    pub fn number(&self) -> u32 {
        self.index + 1
    }

    pub fn name(&self) -> String {
        let index = self.index as usize;
        if index < NAMES.len() {
            NAMES[index].to_string()
        } else {
            format!("LEGEND {}", index - NAMES.len() + 1)
        }
    }

    /// The numbers of the tier's boards, first and last included.
    pub fn boards(&self) -> RangeInclusive<u32> {
        let first = self.index * BOARDS_PER_TIER + 1;
        first..=first + BOARDS_PER_TIER - 1
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fifteen_boards_make_a_tier() {
        assert_eq!(Tier::for_board(1).index, 0);
        assert_eq!(Tier::for_board(15).index, 0);
        assert_eq!(Tier::for_board(16).index, 1);
        assert_eq!(Tier::for_board(0).index, 0);
    }

    #[test]
    fn names_and_boards() {
        assert_eq!(Tier::for_board(1).name(), "TIDE");
        assert_eq!(Tier::for_board(16).name(), "DEEP");
        assert_eq!(Tier::for_board(16).boards(), 16..=30);
        assert_eq!(Tier::for_board(151).name(), "LEGEND 1");
    }

    #[test]
    fn every_board_is_in_its_own_tier() {
        for number in 1..=300 {
            assert!(Tier::for_board(number).boards().contains(&number));
        }
    }
}
