use serde::{Deserialize, Serialize};
use std::collections::HashSet;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct Pos {
    pub x: i32,
    pub y: i32,
}

impl Pos {
    pub const fn new(x: i32, y: i32) -> Self {
        Self { x, y }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct Bounds {
    pub width: i32,
    pub height: i32,
}

impl Bounds {
    pub const fn new(width: i32, height: i32) -> Self {
        Self { width, height }
    }

    pub fn contains(&self, pos: Pos) -> bool {
        pos.x >= 0 && pos.y >= 0 && pos.x < self.width && pos.y < self.height
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct PlacementCell {
    pub x: i32,
    pub y: i32,
    pub valid: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Grid {
    bounds: Bounds,
    occupied: HashSet<Pos>,
}

impl Grid {
    pub fn new(bounds: Bounds) -> Self {
        Self { bounds, occupied: HashSet::new() }
    }

    pub fn placement_cells(&self, origin: Pos, footprint: (u32, u32)) -> Vec<PlacementCell> {
        let (width, height) = footprint;
        let mut cells = Vec::with_capacity((width * height) as usize);
        for dy in 0..height as i32 {
            for dx in 0..width as i32 {
                let position = Pos::new(origin.x + dx, origin.y + dy);
                cells.push(PlacementCell {
                    x: position.x,
                    y: position.y,
                    valid: self.bounds.contains(position) && !self.occupied.contains(&position),
                });
            }
        }
        cells
    }

    pub fn bounds(&self) -> Bounds {
        self.bounds
    }

    pub fn is_occupied(&self, pos: Pos) -> bool {
        self.occupied.contains(&pos)
    }

    pub fn can_place(&self, origin: Pos, footprint: (u32, u32)) -> bool {
        let (w, h) = footprint;
        (0..h as i32).all(|dy| {
            (0..w as i32).all(|dx| {
                let p = Pos::new(origin.x + dx, origin.y + dy);
                self.bounds.contains(p) && !self.occupied.contains(&p)
            })
        })
    }

    pub fn occupy(&mut self, origin: Pos, footprint: (u32, u32)) -> bool {
        if !self.can_place(origin, footprint) {
            return false;
        }
        let (w, h) = footprint;
        for dy in 0..h as i32 {
            for dx in 0..w as i32 {
                self.occupied.insert(Pos::new(origin.x + dx, origin.y + dy));
            }
        }
        true
    }

    pub fn release(&mut self, origin: Pos, footprint: (u32, u32)) {
        let (w, h) = footprint;
        for dy in 0..h as i32 {
            for dx in 0..w as i32 {
                self.occupied.remove(&Pos::new(origin.x + dx, origin.y + dy));
            }
        }
    }

    pub fn occupied_len(&self) -> usize {
        self.occupied.len()
    }
}

#[derive(Debug, Clone, Copy, Serialize, Deserialize)]
pub struct Iso {
    pub tile_width: f32,
    pub tile_height: f32,
    pub height_step: f32,
}

impl Iso {
    pub const fn new(tile_width: f32, tile_height: f32, height_step: f32) -> Self {
        Self { tile_width, tile_height, height_step }
    }

    pub fn project(&self, x: f32, y: f32, z: f32) -> (f32, f32) {
        (
            (x - y) * self.tile_width / 2.0,
            (x + y) * self.tile_height / 2.0 - z * self.height_step,
        )
    }

    pub fn unproject(&self, sx: f32, sy: f32) -> (f32, f32) {
        let x = (sx / (self.tile_width / 2.0) + sy / (self.tile_height / 2.0)) / 2.0;
        let y = (sy / (self.tile_height / 2.0) - sx / (self.tile_width / 2.0)) / 2.0;
        (x, y)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn placement_respects_bounds() {
        let grid = Grid::new(Bounds::new(4, 4));
        assert!(grid.can_place(Pos::new(0, 0), (2, 2)));
        assert!(!grid.can_place(Pos::new(3, 3), (2, 2)));
    }

    #[test]
    fn placement_respects_occupancy() {
        let mut grid = Grid::new(Bounds::new(8, 8));
        assert!(grid.occupy(Pos::new(1, 1), (2, 2)));
        assert!(!grid.occupy(Pos::new(2, 2), (2, 2)));
        assert_eq!(grid.occupied_len(), 4);
        grid.release(Pos::new(1, 1), (2, 2));
        assert!(grid.occupy(Pos::new(2, 2), (2, 2)));
    }

    #[test]
    fn iso_roundtrip() {
        let iso = Iso::new(64.0, 32.0, 16.0);
        let (sx, sy) = iso.project(12.0, 7.0, 0.0);
        let (x, y) = iso.unproject(sx, sy);
        assert!((x - 12.0).abs() < 0.001);
        assert!((y - 7.0).abs() < 0.001);
    }

    #[test]
    fn placement_cells_mark_bounds_and_occupancy() {
        let mut grid = Grid::new(Bounds::new(4, 4));
        grid.occupy(Pos::new(1, 1), (2, 2));
        let cells = grid.placement_cells(Pos::new(0, 0), (3, 3));
        assert_eq!(cells.len(), 9);
        assert!(cells.iter().find(|cell| cell.x == 0 && cell.y == 0).unwrap().valid);
        assert!(!cells.iter().find(|cell| cell.x == 1 && cell.y == 1).unwrap().valid);
        assert!(!grid.placement_cells(Pos::new(3, 3), (2, 2)).iter().find(|cell| cell.x == 4 && cell.y == 3).unwrap().valid);
    }
}
