use empires_buildings::Catalog;
use empires_economy::{Resource, Wallet};
use empires_save::SaveStore;
use empires_sim::{Command, Engine};
use empires_world::Bounds;
use jni::objects::{JObject, JString};
use jni::sys::{jboolean, jint, jlong, jstring, JNI_FALSE, JNI_TRUE};
use jni::JNIEnv;
use std::sync::Mutex;

const SLOT: i64 = 1;

struct Inner {
    engine: Engine,
    store: Option<SaveStore>,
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

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeCreate(
    mut env: JNIEnv,
    _this: JObject,
    catalog: JString,
    resources: JString,
    save_path: JString,
) -> jlong {
    let catalog_json: String = env.get_string(&catalog).map(Into::into).unwrap_or_default();
    let resources_json: String = env.get_string(&resources).map(Into::into).unwrap_or_default();
    let path: String = env.get_string(&save_path).map(Into::into).unwrap_or_default();
    let catalog = Catalog::from_json(&catalog_json).unwrap_or_default();
    let store = SaveStore::open(&path).ok();
    let mut engine = Engine::new(catalog, Bounds::new(200, 200));
    engine.wallet = wallet_from_json(&resources_json);
    if let Some(store) = &store {
        if let Ok(Some(loaded)) = Engine::load(store, SLOT) {
            engine = loaded;
        }
    }
    let handle = Handle { inner: Mutex::new(Inner { engine, store }) };
    Box::into_raw(Box::new(handle)) as jlong
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeDestroy(
    _env: JNIEnv,
    _this: JObject,
    ptr: jlong,
) {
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
    let result = with_inner(ptr, "[]".into(), |inner| {
        events_json(inner.engine.apply(Command::PlaceBuilding { def_id: id, x, y }))
    });
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeAdvance(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    ms: jlong,
) -> jstring {
    let result = with_inner(ptr, "[]".into(), |inner| {
        events_json(inner.engine.apply(Command::Advance { ms: ms.max(0) as u64 }))
    });
    text(&mut env, result)
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeCollect(
    mut env: JNIEnv,
    _this: JObject,
    ptr: jlong,
    uid: jlong,
) -> jstring {
    let result = with_inner(ptr, "[]".into(), |inner| {
        events_json(inner.engine.apply(Command::Collect { uid: uid.max(0) as u64 }))
    });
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
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeSave(
    _env: JNIEnv,
    _this: JObject,
    ptr: jlong,
) -> jboolean {
    let Some(handle) = handle(ptr) else {
        return JNI_FALSE;
    };
    let Ok(inner) = handle.inner.lock() else {
        return JNI_FALSE;
    };
    let Some(store) = &inner.store else {
        return JNI_FALSE;
    };
    match inner.engine.save(store, SLOT) {
        Ok(()) => JNI_TRUE,
        Err(_) => JNI_FALSE,
    }
}

#[no_mangle]
pub extern "system" fn Java_org_raisetheempires_nativeport_engine_NativeEngine_nativeLoad(
    _env: JNIEnv,
    _this: JObject,
    ptr: jlong,
) -> jboolean {
    let Some(handle) = handle(ptr) else {
        return JNI_FALSE;
    };
    let Ok(mut inner) = handle.inner.lock() else {
        return JNI_FALSE;
    };
    let Some(store) = &inner.store else {
        return JNI_FALSE;
    };
    let Ok(Some(loaded)) = Engine::load(store, SLOT) else {
        return JNI_FALSE;
    };
    inner.engine = loaded;
    JNI_TRUE
}
