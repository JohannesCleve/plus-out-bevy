use std::ops::RangeInclusive;

pub const BOARDS_PER_TIER: u32 = 15;

const NAMES: [&str; 10] = [
    "TIDE", "DEEP", "DUSK", "SLATE", "MOON", "PLUM", "WINE", "JADE", "VOID", "AURORA",
];

/// A group of fifteen boards, shown to players as a chapter. Tiers run from
/// calm to intense, and entering a new one is a milestone.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct Tier {
    /// Counts from 0.
    pub index: u32,
}

impl Tier {
    /// The tier holding board `number`. Board 0 counts as the first tier.
    pub fn for_board(number: u32) -> Tier {
        Tier {
            index: number.saturating_sub(1) / BOARDS_PER_TIER,
        }
    }

    /// Counts from 1, as players see it.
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

    pub fn boards(&self) -> RangeInclusive<u32> {
        let first = self.index * BOARDS_PER_TIER + 1;
        first..=first + BOARDS_PER_TIER - 1
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn boundaries() {
        let per = BOARDS_PER_TIER;
        assert!(Tier::for_board(1).index == 0 && Tier::for_board(per).index == 0);
        assert!(Tier::for_board(per + 1).index == 1 && Tier::for_board(2 * per).index == 1);
        assert_eq!(Tier::for_board(2 * per + 1).index, 2);
        assert_eq!(Tier::for_board(0).index, 0);
    }

    #[test]
    fn names_and_ranges() {
        let per = BOARDS_PER_TIER;
        assert_eq!(Tier::for_board(1).name(), "TIDE");
        assert_eq!(Tier::for_board(per + 1).name(), "DEEP");
        assert_eq!(Tier::for_board(per + 1).boards(), per + 1..=2 * per);
        assert_eq!(Tier::for_board(10 * per).name(), "AURORA");
        assert_eq!(Tier::for_board(10 * per + 1).name(), "LEGEND 1");
        assert_eq!(Tier::for_board(20 * per + 5).number(), 21);
    }

    #[test]
    fn every_board_belongs_to_its_own_range() {
        for n in 1..=300 {
            assert!(Tier::for_board(n).boards().contains(&n));
        }
    }
}
