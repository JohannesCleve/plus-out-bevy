pub const SIZE: usize = 5;
pub const CELL_COUNT: usize = SIZE * SIZE;
pub const MODULUS: u8 = 4;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_board_has_25_cells() {
        assert_eq!(CELL_COUNT, 25);
    }

    #[test]
    fn a_value_wraps_from_3_back_to_0() {
        assert_eq!((3 + 1) % MODULUS, 0);
    }
}
