"""把 RobotArm.urdf 转成可在 MuJoCo 中控制的 arm.xml。

用法（在本文件夹内）:
    source ~/mujoco_env/bin/activate
    python urdf_to_mjcf.py                 # 生成 arm.xml
    python -m mujoco.viewer --mjcf=arm.xml # 打开查看

做了这些事:
  1. 给每个 link 复制一份 <collision>（和 visual 用同一个 STL），
     这样 MuJoCo 能根据网格体积自动计算质量和惯性（原 URDF 没有 <inertial>）。
  2. 加上 <mujoco><compiler/></mujoco> 让 MuJoCo 找到 meshes。
  3. 导出 MJCF，再加入：地面、灯光、关节阻尼，以及每个关节一个位置伺服执行器。
原始 RobotArm.urdf 不会被修改。
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco

HERE = Path(__file__).resolve().parent
SRC = HERE / sys.argv[1] if len(sys.argv) > 1 else HERE / "RobotArm.urdf"
OUT = HERE / "arm.xml"

DENSITY = 600     # kg/m^3，约等于 3D 打印件（PLA 实心是 1250）
KP = 30           # 位置伺服刚度
DAMPING = 0.5     # 关节阻尼
ARMATURE = 0.01   # 电机转子惯量，提升数值稳定性

GRIPPER_JOINT = "Rotation6"   # 驱动可动手指的关节，0 = 闭合，1.57 = 全开
GRIP_KP = 10
GRIP_FORCE = 1.0              # N·m，手指长约 6 cm → 夹持力约 15 N
CUBE_POS = [0.0, 0.22, 0.0125]

# 两根手指的碰撞垫（box），坐标是在 STL 上量出来的：
#   固定手指长在 wan2（EEE.stl）上，可动手指长在 zhua（FFF.stl）上。
#   (body, 中心 pos, 半尺寸 size, 绕 x 轴倾角 rad)
FINGERS = [
    ("wan2", "finger_fixed", [0, 0.0200, 0.0759], [0.009, 0.006, 0.030], 0.1475),
    ("zhua", "finger_moving", [0, 0.0082, 0.0599], [0.009, 0.006, 0.025], -0.157),
    # 掌心挡板：两指是 V 形，夹紧时会把物体往指根挤，这块板挡住它
    ("wan2", "palm", [0, 0.0, 0.037], [0.015, 0.02, 0.004], 0.0),
]


def add_finger_pads(spec):
    """STL 被当作凸包做碰撞，会把两指间的空隙填满，夹不住东西。
    因此夹爪的 STL 只用于显示，碰撞改用贴合手指内侧的两块 box。"""
    import math
    for body_name, *_ in FINGERS:
        for g in spec.body(body_name).geoms:
            g.contype = 0
            g.conaffinity = 0
    for body_name, name, pos, size, tilt in FINGERS:
        pad = spec.body(body_name).add_geom(
            name=name, type=mujoco.mjtGeom.mjGEOM_BOX, pos=pos, size=size,
            quat=[math.cos(tilt / 2), math.sin(tilt / 2), 0, 0],
            rgba=[0.15, 0.15, 0.15, 0.6], contype=2, conaffinity=1,
            condim=4, friction=[1.5, 0.02, 0.002], density=0)
        pad.solref = [0.004, 1]


def prepare_urdf(src: Path) -> str:
    tree = ET.parse(src)
    robot = tree.getroot()
    mj = ET.Element("mujoco")
    ET.SubElement(mj, "compiler", meshdir="./", fusestatic="false",
                  discardvisual="true", balanceinertia="true")
    robot.insert(0, mj)
    for link in robot.findall("link"):
        if link.find("collision") is None:
            for vis in link.findall("visual"):
                col = ET.SubElement(link, "collision")
                for child in vis:
                    if child.tag in ("geometry", "origin"):
                        col.append(child)
    return ET.tostring(robot, encoding="unicode")


def main():
    urdf_xml = prepare_urdf(SRC)
    tmp = HERE / ".arm_tmp.urdf"
    tmp.write_text(urdf_xml, encoding="utf-8")
    try:
        # 先导出一次拿到结构（此时没有质量也没关系，导出前设置 density）
        spec = mujoco.MjSpec.from_file(str(tmp))
    finally:
        tmp.unlink(missing_ok=True)

    spec.compiler.inertiafromgeom = mujoco.mjtInertiaFromGeom.mjINERTIAFROMGEOM_TRUE
    spec.compiler.discardvisual = False  # 夹爪 STL 改为纯显示后也要保留
    # 碰撞分组：机械臂 contype=2/conaffinity=1 → 连杆之间不互相碰撞
    # （STL 会被当成凸包，U 形支架的凸包会互相“卡住”），但能碰到地面和物体。
    # 以后加入的可抓取物体请用 contype="1" conaffinity="3"。
    for g in spec.geoms:
        g.density = DENSITY
        g.rgba = [0.85, 0.55, 0.25, 1]
        g.contype = 2
        g.conaffinity = 1

    add_finger_pads(spec)

    # 关节参数和执行器
    for j in spec.joints:
        j.damping = [DAMPING, 0, 0]  # MuJoCo 4.x 中 damping 是 3 维（第一项为线性阻尼）
        j.armature = ARMATURE
        lo, hi = j.range
        is_gripper = j.name == GRIPPER_JOINT
        act = spec.add_actuator(name="act_gripper" if is_gripper else f"act_{j.name}",
                                target=j.name, trntype=mujoco.mjtTrn.mjTRN_JOINT)
        # 夹爪用更软的伺服，夹持力约 15 N，避免把物体“挤飞”
        act.set_to_position(kp=GRIP_KP if is_gripper else KP, kv=0.3 if is_gripper else 1.0)
        act.ctrllimited = True
        act.ctrlrange = [lo, hi]
        act.forcelimited = True
        act.forcerange = [-GRIP_FORCE, GRIP_FORCE] if is_gripper else [-5, 5]

    # 地面和灯光
    wb = spec.worldbody
    wb.add_light(pos=[0, 0, 1.5], dir=[0, 0, -1])
    floor = wb.add_geom(type=mujoco.mjtGeom.mjGEOM_PLANE, size=[1, 1, 0.05],
                        rgba=[0.8, 0.8, 0.8, 1], name="floor")
    floor.pos = [0, 0, 0]
    floor.contype = 1
    floor.conaffinity = 2

    # 一个可抓取的小方块（边长 2.5 cm），可在查看器里双击选中后 Ctrl+右键拖动
    cube = wb.add_body(name="cube", pos=CUBE_POS)
    cube.add_freejoint(name="cube_free")
    cube.add_geom(name="cube", type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.0125] * 3,
                  mass=0.03, rgba=[0.2, 0.5, 0.9, 1], contype=1, conaffinity=3,
                  condim=4, friction=[1.0, 0.01, 0.001])

    model = spec.compile()
    OUT.write_text(spec.to_xml(), encoding="utf-8")
    print(f"已生成 {OUT.name}: {model.nbody - 1} 个刚体, {model.njnt} 个关节, {model.nu} 个执行器")
    for i in range(1, model.nbody):
        print(f"  {mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, i):8s} 质量 {model.body_mass[i]:.3f} kg")


if __name__ == "__main__":
    main()
