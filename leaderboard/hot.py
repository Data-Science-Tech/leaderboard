import os
import time
import json
import logging
from threading import Thread
from scenario_runner.scenariomanager.scenario_manager import ScenarioManager
from scenario_runner.scenariomanager.scenario import Scenario
from scenario_runner.scenarios.basic_scenario import BasicScenario
from scenario_runner.scenarios.parking_exit import ParkingExit
from scenario_runner.scenarios.cut_in import CutIn

# ===================== 配置 =====================
SCENES_DIR = "scenes"
SCENE_FILENAME = "scene_config.json"
POLL_INTERVAL = 1.0         # 文件轮询间隔（秒）
SCENE_STABLE_TIME = 0.5     # 文件稳定时间（秒）确认写入完成
LOOP_INTERVAL = 0.05        # 主循环tick间隔（秒）

# 初始化日志
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(message)s')

# ===================== 场景队列 =====================
scene_queue = []
current_scene = None

# ===================== 文件监听线程 =====================
def watch_scenes():
    """监听场景配置文件变化，确保写入完成后加入队列"""
    last_mtime = 0
    last_size = 0
    stable_start = None

    scene_path = os.path.join(SCENES_DIR, SCENE_FILENAME)
    while True:
        if not os.path.exists(scene_path):
            time.sleep(POLL_INTERVAL)
            continue

        mtime = os.path.getmtime(scene_path)
        size = os.path.getsize(scene_path)

        if mtime != last_mtime or size != last_size:
            stable_start = time.time()
            last_mtime = mtime
            last_size = size
        else:
            if stable_start and (time.time() - stable_start) >= SCENE_STABLE_TIME:
                try:
                    with open(scene_path, "r") as f:
                        cfg = json.load(f)
                    scene_queue.append(cfg)
                    logging.info(f"[SceneWatcher] 新场景加入队列: {cfg.get('name', 'unnamed')}")
                except json.JSONDecodeError:
                    logging.warning("[SceneWatcher] JSON解析失败，等待下一轮...")
                stable_start = None

        time.sleep(POLL_INTERVAL)

# 启动文件监听线程
watcher_thread = Thread(target=watch_scenes, daemon=True)
watcher_thread.start()

# ===================== Leaderboard 主循环 =====================
scenario_manager = ScenarioManager()
metrics_manager = None  # 初始化Leaderboard自带 MetricsManager，如果有的话

def build_scenario(cfg, scenario_manager):
    """根据配置动态选择 Scenario 类型"""
    scenario_type = cfg.get("type", "basic").lower()
    if scenario_type == "parking_exit":
        return ParkingExit(cfg, scenario_manager)
    elif scenario_type == "cut_in":
        return CutIn(cfg, scenario_manager)
    else:
        return BasicScenario(cfg, scenario_manager)

logging.info("[MainLoop] 启动 Leaderboard 热加载主循环")
while True:
    # 检查当前场景是否完成
    if current_scene is None or current_scene.done():
        if scene_queue:
            cfg = scene_queue.pop(0)
            logging.info(f"[MainLoop] 加载新场景: {cfg.get('name', 'unnamed')}")

            # 构建 Scenario 对象
            current_scene = build_scenario(cfg, scenario_manager)

            # 初始化actors
            current_scene._initialize_actors()
            # 构建行为树
            current_scene.create_behavior_tree()

            # Metrics 重置
            if metrics_manager:
                metrics_manager.reset()

    # tick 当前场景
    if current_scene:
        current_scene.tick()

    # tick Metrics
    if metrics_manager:
        metrics_manager.tick()

    # 循环间隔控制帧率
    time.sleep(LOOP_INTERVAL)

