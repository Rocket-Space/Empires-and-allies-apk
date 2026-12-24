use empires_buildings::Catalog;
use empires_economy::{Resource, Wallet};
use empires_progression::{MissionBook, TutorialState, TutorialStepDef};
use empires_save::SaveStore;
use empires_sim::{Command, Engine};
use empires_world::Bounds;
use jni::objects::{JObject, JString};
use jni::sys::{jboolean, jint, jlong, jstring, JNI_FALSE, JNI_TRUE};
use jni::JNIEnv;
use std::sync::Mutex;
use std::time::{SystemTime, UNIX_EPOCH};

const SLOT: i64 = 1;

struct Inner {
    engine: Engine,
    store: Option<SaveStore>,
    missions: MissionBook,
    tutorial: TutorialState,
    levels: Vec<i64>,
}

struct Handle {
    inner: Mutex<Inner>,
}

fn handle<'a>(ptr: jlong) -> Option<&'a Handle> {
    if ptr == 0 {
        return None;
    }
    Some(unsafe { &*(ptr as *const Handle) })
}

fn text(env: &mut JNIEnv, value: String) -> jstring {
    env.new_string(value).map(|s| s.into_raw()).unwrap_or(std::ptr::null_mut())
}

fn now_unix_ms() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|duration| duration.as_millis() as u64).unwrap_or(0)
}

fn events_json(events: Vec<empires_sim::Event>) -> String {
    serde_json::to_string(&events).unwrap_or_else(|_| "[]".into())
}

fn wallet_from_json(raw: &str) -> Wallet {
    let mut wallet = Wallet::default();
    if let Ok(values) = serde_json::from_str::<std::collections::BTreeMap<String, i64>>(raw) {
        for (key, value) in values {
            if let Some(resource) = Resource::from_key(&key) {
                let _ = wallet.add(resource, value.max(0));
            }
        }
    }
    wallet
}

fn with_inner(ptr: jlong, fallback: String, f: impl FnOnce(&mut Inner) -> String) -> String {
    let Some(handle) = handle(ptr) else {
        return fallback;
    };
    let Ok(mut inner) = handle.inner.lock() else {
        return fallback;
    };
    f(&mut inner)
}

fn apply(inner: &mut Inner, command: Command) -> String {
    let events = inner.engine.apply(command);
    events_json(events)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeCreate(
    mut env: JNIEnv,
    _this: JObject,
    catalog: JString,
    resources: JString,
    missions: JString,
    tutorial: JString,
    levels: JString,
    save_path: JString,
) -> jlong {
    let catalog_json: String = env.get_string(&catalog).map(Into::into).unwrap_or_default();
    let resources_json: String = env.get_string(&resources).map(Into::into).unwrap_or_default();
    let missions_json: String = env.get_string(&missions).map(Into::into).unwrap_or_default();
    let tutorial_json: String = env.get_string(&tutorial).map(Into::into).unwrap_or_default();
    let levels_json: String = env.get_string(&levels).map(Into::into).unwrap_or_default();
    let path: String = env.get_string(&save_path).map(Into::into).unwrap_or_default();
    let catalog = Catalog::from_json(&catalog_json).unwrap_or_default();
    let mission_book = MissionBook::from_json(&missions_json).unwrap_or_default();
    let tutorial_steps: Vec<TutorialStepDef> = serde_json::from_str(&tutorial_json).unwrap_or_default();
    let tutorial_state = TutorialState::new(tutorial_steps);
    let levels: Vec<i64> = serde_json::from_str::<Vec<serde_json::Value>>(&levels_json)
        .unwrap_or_default()
        .iter()
        .filter_map(|row| row.get("required_xp").and_then(|value| value.as_i64()))
        .collect();
    let store = SaveStore::open(&path).ok();
    let mut engine = Engine::new(catalog, Bounds::new(200, 200), mission_book.clone(), tutorial_state.clone());
    engine.set_level_curve(levels.clone());
    engine.wallet = wallet_from_json(&resources_json);
    if engine.wallet.get(empires_economy::Resource::Energy) == 0 {
        engine.wallet.set(empires_economy::Resource::Energy, 25);
    }
    if let Some(store) = &store {
        if let Ok(Some(mut loaded)) = Engine::load(store, SLOT) {
            loaded.install_progression(mission_book.clone(), tutorial_state.clone());
            loaded.set_level_curve(levels.clone());
            loaded.sync(now_unix_ms());
            engine = loaded;
        }
    }
    engine.sync(now_unix_ms());
    let handle = Handle { inner: Mutex::new(Inner { engine, store, missions: mission_book, tutorial: tutorial_state, levels }) };
    Box::into_raw(Box::new(handle)) as jlong
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeDestroy(_env: JNIEnv, _this: JObject, ptr: jlong) {
    if ptr != 0 {
        unsafe {
            drop(Box::from_raw(ptr as *mut Handle));
        }
    }
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeSeedIsland(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    island: JString,
) -> jint {
    let raw: String = env.get_string(&island).map(Into::into).unwrap_or_default();
    let Some(handle) = handle(ptr) else {
        return -1;
    };
    let Ok(mut inner) = handle.inner.lock() else {
        return -1;
    };
    inner.engine.seed_island(&raw).map(|n| n as jint).unwrap_or(-1)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativePlace(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    def_id: JString,
    x: jint,
    y: jint,
) -> jstring {
    let id: String = env.get_string(&def_id).map(Into::into).unwrap_or_default();
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::PlaceBuilding { def_id: id, x, y }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeAdvance(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    ms: jlong,
) -> jstring {
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::Advance { ms: ms.max(0) as u64 }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeSync(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    now_unix_ms: jlong,
) -> jstring {
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::Sync { now_unix_ms: now_unix_ms.max(0) as u64 }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeCollect(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    uid: jlong,
) -> jstring {
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::Collect { uid: uid.max(0) as u64 }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeAvatarAction(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    uid: jlong,
    action: JString,
) -> jstring {
    let action_string = env.get_string(&action).map(Into::into).unwrap_or_default();
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::AvatarAction { action: action_string, uid: uid.max(0) as u64 }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeTrain(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    uid: jlong,
    unit_id: JString,
) -> jstring {
    let unit: String = env.get_string(&unit_id).map(Into::into).unwrap_or_default();
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::TrainUnit { uid: uid.max(0) as u64, unit_id: unit }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeCollectUnit(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    uid: jlong,
) -> jstring {
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::CollectUnit { uid: uid.max(0) as u64 }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeUpgrade(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    uid: jlong,
) -> jstring {
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::UpgradeBuilding { uid: uid.max(0) as u64 }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativePreview(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    def_id: JString,
    x: jint,
    y: jint,
) -> jstring {
    let id: String = env.get_string(&def_id).map(Into::into).unwrap_or_default();
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::PreviewPlacement { def_id: id, x, y }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeRemove(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    uid: jlong,
) -> jstring {
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::RemoveBuilding { uid: uid.max(0) as u64 }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeRepair(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    uid: jlong,
) -> jstring {
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::RepairBuilding { uid: uid.max(0) as u64 }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeMove(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    uid: jlong,
    x: jint,
    y: jint,
) -> jstring {
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::MoveBuilding { uid: uid.max(0) as u64, x, y }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeMissionEvent(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    action: JString,
    targets: JString,
    amount: jlong,
) -> jstring {
    let action: String = env.get_string(&action).map(Into::into).unwrap_or_default();
    let targets: String = env.get_string(&targets).map(Into::into).unwrap_or_default();
    let values = targets.split('|').map(|value| value.trim().to_string()).filter(|value| !value.is_empty()).collect();
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::MissionEvent { action, targets: values, amount: amount.max(0) }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeClaimMission(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    mission_id: JString,
) -> jstring {
    let id: String = env.get_string(&mission_id).map(Into::into).unwrap_or_default();
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::ClaimMission { mission_id: id }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeTutorialEvent(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    event: JString,
    param: JString,
) -> jstring {
    let event: String = env.get_string(&event).map(Into::into).unwrap_or_default();
    let param: String = env.get_string(&param).map(Into::into).unwrap_or_default();
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::TutorialEvent { event, param }));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeSkipTutorial(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
) -> jstring {
    let result = with_inner(ptr, "[]".into(), |inner| apply(inner, Command::SkipTutorial));
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeSnapshot(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
) -> jstring {
    let result = with_inner(ptr, "{}".into(), |inner| {
        serde_json::to_string(&inner.engine.snapshot()).unwrap_or_else(|_| "{}".into())
    });
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeSave(_env: JNIEnv, _this: JObject, ptr: jlong) -> jboolean {
    let Some(handle) = handle(ptr) else {
        return JNI_FALSE;
    };
    let Ok(mut inner) = handle.inner.lock() else {
        return JNI_FALSE;
    };
    inner.engine.sync(now_unix_ms());
    let Some(store) = &inner.store else {
        return JNI_FALSE;
    };
    match inner.engine.save(store, SLOT) {
        Ok(()) => JNI_TRUE,
        Err(_) => JNI_FALSE,
    }
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeLoad(_env: JNIEnv, _this: JObject, ptr: jlong) -> jboolean {
    let Some(handle) = handle(ptr) else {
        return JNI_FALSE;
    };
    let Ok(mut inner) = handle.inner.lock() else {
        return JNI_FALSE;
    };
    let Some(store) = &inner.store else {
        return JNI_FALSE;
    };
    let Ok(Some(mut loaded)) = Engine::load(store, SLOT) else {
        return JNI_FALSE;
    };
    loaded.install_progression(inner.missions.clone(), inner.tutorial.clone());
    loaded.set_level_curve(inner.levels.clone());
    loaded.sync(now_unix_ms());
    inner.engine = loaded;
    JNI_TRUE
}
