use rusqlite::{params, Connection, OptionalExtension};
use serde::{de::DeserializeOwned, Serialize};
use thiserror::Error;

#[derive(Debug, Error)]
pub enum SaveError {
    #[error("sqlite error: {0}")]
    Sqlite(#[from] rusqlite::Error),
    #[error("json error: {0}")]
    Json(#[from] serde_json::Error),
    #[error("checksum mismatch for slot {0}")]
    Checksum(i64),
    #[error("unsupported save version {found}, expected {expected}")]
    Version { found: u32, expected: u32 },
}

pub const SCHEMA_VERSION: u32 = 2;

pub struct SaveStore {
    conn: Connection,
}

fn checksum(bytes: &[u8]) -> u64 {
    let mut hash: u64 = 0xcbf29ce484222325;
    for byte in bytes {
        hash ^= *byte as u64;
        hash = hash.wrapping_mul(0x100000001b3);
    }
    hash
}

impl SaveStore {
    pub fn open(path: &str) -> Result<Self, SaveError> {
        let store = Self { conn: Connection::open(path)? };
        store.migrate()?;
        Ok(store)
    }

    pub fn open_memory() -> Result<Self, SaveError> {
        let store = Self { conn: Connection::open_in_memory()? };
        store.migrate()?;
        Ok(store)
    }

    fn migrate(&self) -> Result<(), SaveError> {
        self.conn.execute_batch(
            "CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied_at INTEGER NOT NULL);
             CREATE TABLE IF NOT EXISTS save_slot (
                 slot INTEGER PRIMARY KEY,
                 version INTEGER NOT NULL,
                 payload TEXT NOT NULL,
                 checksum INTEGER NOT NULL,
                 updated_at INTEGER NOT NULL
             );",
        )?;
        self.conn.execute(
            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (?1, strftime('%s','now'))",
            params![SCHEMA_VERSION],
        )?;
        Ok(())
    }

    pub fn write<T: Serialize>(&self, slot: i64, version: u32, value: &T) -> Result<(), SaveError> {
        let payload = serde_json::to_string(value)?;
        let hash = checksum(payload.as_bytes()) as i64;
        self.conn.execute(
            "INSERT INTO save_slot(slot, version, payload, checksum, updated_at)
             VALUES (?1, ?2, ?3, ?4, strftime('%s','now'))
             ON CONFLICT(slot) DO UPDATE SET version=excluded.version, payload=excluded.payload,
             checksum=excluded.checksum, updated_at=excluded.updated_at",
            params![slot, version, payload, hash],
        )?;
        Ok(())
    }

    pub fn read<T: DeserializeOwned>(&self, slot: i64) -> Result<Option<T>, SaveError> {
        let row: Option<(u32, String, i64)> = self
            .conn
            .query_row("SELECT version, payload, checksum FROM save_slot WHERE slot = ?1", params![slot], |row| {
                Ok((row.get(0)?, row.get(1)?, row.get(2)?))
            })
            .optional()?;
        let Some((version, payload, hash)) = row else {
            return Ok(None);
        };
        if version > SCHEMA_VERSION {
            return Err(SaveError::Version { found: version, expected: SCHEMA_VERSION });
        }
        if checksum(payload.as_bytes()) as i64 != hash {
            return Err(SaveError::Checksum(slot));
        }
        Ok(Some(serde_json::from_str(&payload)?))
    }

    pub fn delete(&self, slot: i64) -> Result<(), SaveError> {
        self.conn.execute("DELETE FROM save_slot WHERE slot = ?1", params![slot])?;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde::Deserialize;

    #[derive(Debug, PartialEq, Serialize, Deserialize)]
    struct State {
        level: u32,
        coins: i64,
    }

    #[test]
    fn roundtrip() {
        let store = SaveStore::open_memory().unwrap();
        let state = State { level: 7, coins: 120 };
        store.write(1, SCHEMA_VERSION, &state).unwrap();
        let loaded: State = store.read(1).unwrap().unwrap();
        assert_eq!(loaded, state);
    }

    #[test]
    fn overwrite_and_delete() {
        let store = SaveStore::open_memory().unwrap();
        store.write(1, SCHEMA_VERSION, &State { level: 1, coins: 1 }).unwrap();
        store.write(1, SCHEMA_VERSION, &State { level: 2, coins: 2 }).unwrap();
        let loaded: State = store.read(1).unwrap().unwrap();
        assert_eq!(loaded, State { level: 2, coins: 2 });
        store.delete(1).unwrap();
        assert!(store.read::<State>(1).unwrap().is_none());
    }

    #[test]
    fn detects_corruption() {
        let store = SaveStore::open_memory().unwrap();
        store.write(1, SCHEMA_VERSION, &State { level: 1, coins: 1 }).unwrap();
        store.conn.execute("UPDATE save_slot SET payload = '{\"level\":9,\"coins\":9}' WHERE slot = 1", []).unwrap();
        assert!(matches!(store.read::<State>(1), Err(SaveError::Checksum(1))));
    }

    #[derive(Debug, PartialEq, Serialize, Deserialize)]
    struct OldState {
        level: u32,
    }

    #[derive(Debug, PartialEq, Serialize, Deserialize)]
    struct NewState {
        level: u32,
        #[serde(default)]
        coins: i64,
    }

    #[test]
    fn migrates_older_version_with_defaults() {
        let store = SaveStore::open_memory().unwrap();
        store.write(1, 1, &OldState { level: 4 }).unwrap();
        let loaded: NewState = store.read(1).unwrap().unwrap();
        assert_eq!(loaded, NewState { level: 4, coins: 0 });
    }

    #[test]
    fn rejects_future_version() {
        let store = SaveStore::open_memory().unwrap();
        store.write(1, SCHEMA_VERSION + 1, &State { level: 1, coins: 1 }).unwrap();
        assert!(matches!(store.read::<State>(1), Err(SaveError::Version { .. })));
    }
}
