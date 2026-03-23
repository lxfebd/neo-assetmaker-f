import os
import json
import subprocess
import InquirerPy
from InquirerPy.base.control import Choice
import requests
import hashlib
import time

FLASHER_VERSION = 2


"""
这个是静态网页，我会用nginx直接重定向到固定的地址
但是在过程中nginx的日志会记录rev 和 screen，
这个日志会同步到阿里云sls，然后我就能偷看有多少人用我的程序了。
"""
MANIFEST_URL = "https://epflash.iccmc.cc/{rev}/{screen}/manifest.json"

header = f"""
电子通行证烧录程序。 Proj0cpy 专用版 v{FLASHER_VERSION}
罗德岛工程部 (c)1097
"""
pre_flash_alert = f"""
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
烧录将会清除设备内所有数据，请提前备份好资源文件！
请确认你的设备的版本并选择正确的配置文件！
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
.
请按住设备开关旁的按钮（FEL按钮），并打开设备电源，
等待几秒钟后松开FEL按钮，将设备连接上电脑。
"""

eula = """本程序联网，会向白银的服务器获取烧录资源信息。
在这个过程中白银会收集您的复刻设备版本、屏幕类型以用于统计分析。
（我想看看之后下载素材的时候流量会有多大 以便及时跑路）
如果你不同意，请关闭本程序。
请确认你已阅读并理解本协议的内容。
"""

eula_reject_message = """好吧qwq 这样，你可以这样刷机
从这里，buildroot的release
https://github.com/rhodesepass/buildroot/releases
下载这三个文件。
u-boot-sunxi-with-nand-spl.bin
rootfs_ubi.img
boot_ubi.img

编辑bootenv.txt，内容是：
device_rev="0.3"（0.2/0.3/0.5/0.6)
screen="hsd"(boe/hsd/laowu)
(这里加一个换行，然后加一个\\0x00)

xfel spinand erase 0 0x8000000
xfel spinand write 0 u-boot-sunxi-with-nand-spl.bin
xfel spinand write 0xfa000 bootenv.txt
xfel reset

然后我把设备踢到dfu模式，之后执行：
dfu-util.exe -R -a boot -D boot_ubi.img
等待1秒钟设备重新进入DFU
dfu-util.exe -R -a rootfs -D rootfs_ubi.img
然后应该就烧好了！
"""

BIN_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "bin"))
os.environ["PATH"] += os.pathsep + BIN_PATH

CONFIG_TEMPLATE = {
    "driver_installed": False,
    "eula_accepted": False,
}

APP_DATA_PATH = os.path.abspath(os.path.join(os.environ["APPDATA"], ".epass-flasher"))
if not os.path.exists(APP_DATA_PATH):
    os.makedirs(APP_DATA_PATH)

CONFIG_FILE = os.path.join(APP_DATA_PATH, "config.json")
if not os.path.exists(CONFIG_FILE):
    with open(CONFIG_FILE, "w") as f:
        json.dump(CONFIG_TEMPLATE, f)

CONFIG = json.load(open(CONFIG_FILE))

def config_write(key, value):
    CONFIG[key] = value
    with open(CONFIG_FILE, "w") as f:
        json.dump(CONFIG, f)

CACHE_PATH = os.path.join(APP_DATA_PATH, "cache")
if not os.path.exists(CACHE_PATH):
    os.makedirs(CACHE_PATH)

def ask_for_eula():
    if CONFIG["eula_accepted"]:
        return
    print(eula)
    questions = [
        {
            "type": "confirm",
            "message": "是否同意本协议(秋梨膏！(ಥ_ಥ))",
            "name": "proceed",
            "default": True,
        }
    ]
    answer = InquirerPy.prompt(questions)
    if answer["proceed"]:
        config_write("eula_accepted", True)
    else:
        print(eula_reject_message)
        input("按回车键退出...")
        exit(1)

def check_and_prompt_install_driver():
    if not CONFIG["driver_installed"]:
        print("唔，你好像是第一次运行本程序...此为2.4+重构版本，驱动需要重新安装，否则无法正常输入固件。")
        questions = [
            {
                "type": "confirm",
                "message": "要帮你安装刷机驱动吗？",
                "name": "proceed",
                "default": True,
            }
        ]
        answer = InquirerPy.prompt(questions)
        if answer["proceed"]:
            subprocess.run([os.path.join(BIN_PATH, "drv_install.bat")], shell=True)
            print("装好以后重启一下设备——")
            input("请等待驱动安装完成后，按回车键继续~")
            config_write("driver_installed", True)

def get_manifest():
    questions = [
        {
            "type": "list",
            "message": "请选择你的设备版本（以丝印为准）",
            "name": "rev",
            "choices": [
                Choice(name="0.2系列", value="0.2"),
                Choice(name="0.3/0.4系列(0.3/0.3.1/0.4/....)", value="0.3"),
                Choice(name="0.5系列(0.5/0.5.1)", value="0.5"),
                Choice(name="0.6系列", value="0.6"),
            ]
        },
        {
            "type": "list",
            "message": "请选择你的屏幕类型（不确定的话 问一下卖家是什么液晶）",
            "name": "screen",
            "choices": [
                Choice(name="京东方/BOE（没法旋转，冠显等商家）", value="boe"),
                Choice(name="瀚彩/HSD（金逸晨、鑫睿等商家）", value="hsd"),
                Choice(name="老五电子买的3块钱的屏幕", value="laowu"),
            ]
        }
    ]
    answer = InquirerPy.prompt(questions)
    response = requests.get(MANIFEST_URL.format(rev=answer["rev"], screen=answer["screen"]))
    if not response.ok:
        print(f"获取烧录描述失败: {response.status_code} {response.text}")
        input("按回车键退出...")
        exit(1)
    
    manifest = response.json()
    if manifest["flasher"]["latest_version"] > FLASHER_VERSION:
        print(f"有新版本的刷机程序，可以下载最新版本:")
        print(f"{manifest['flasher']['url']}")
    
    return answer["rev"], answer["screen"], manifest

def ask_for_version_and_download_files(manifest):
    questions = [
        {
            "type": "list",
            "message": "请选择你要烧录的版本",
            "name": "version",
            "choices": [
                Choice(
                    name=item["type"] + ":" + item["title"] + item["commit"], 
                    value=item
                ) for item in manifest["manifest"]
            ],
        }
    ]
    item = InquirerPy.prompt(questions)["version"]
    if item["minimal_flasher_version"] > FLASHER_VERSION:
        print(f"您需要使用最新版本的刷机程序，请下载最新版本: {manifest['flasher']['url']}")
        input("按回车键退出...")
        exit(1)

    print("您想要烧录的版本是: " + item["type"] + ":" + item["title"] +"-"+ item["commit"])
    print(item["description"])
    print("==========================")


    if not os.path.exists(os.path.join(CACHE_PATH, item["version"])):
        os.makedirs(os.path.join(CACHE_PATH, item["version"]))

    file_to_download = []
    for file in item["files"]:
        cache_file_path = os.path.join(CACHE_PATH, item["version"], file["name"])
        if os.path.exists(cache_file_path):
            hash = hashlib.sha256(open(cache_file_path, "rb").read()).hexdigest()
            if hash == file["hash"]:
                continue
            else:
                print(f"文件{file['name']}的哈希值不匹配，重新下载")
                os.remove(cache_file_path)
        else:
            print(f"文件{file['name']}不存在，重新下载")

        file_to_download.append(file)
    
    if len(file_to_download) > 0:
        print("即将下载以下文件:")
        for file in file_to_download:
            print(f"  - {file['name']}")

        questions = [
            {
                "type": "list",
                "message": "请选择下载源",
                "name": "mirror",
                "choices": [
                    Choice(
                        name=item["name"],
                        value=item["url"]
                    ) for item in manifest["available_mirror"]
                ],
            }
        ]
        mirror = InquirerPy.prompt(questions)["mirror"]
        for file in file_to_download:
            url = mirror.replace("${version}", item["version"]).replace("${file}", file["name"])
            response = requests.get(url)
            if not response.ok:
                print(f"下载文件失败: {response.status_code} {response.text}")
                input("按回车键退出...")
                exit(1)
            hash = hashlib.sha256(response.content).hexdigest()
            if hash != file["hash"]:
                print(f"文件{file['name']}的哈希值不匹配. 请检查网络连接或尝试更换下载源.")
                input("按回车键退出...")
                exit(1)
            with open(os.path.join(CACHE_PATH, item["version"], file["name"]), "wb") as f:
                f.write(response.content)
            print(f"文件{file['name']}下载完成")
    print("所有文件下载完成")

    result = {
        "uboot":"",
        "rootfs": "",
        "boot": ""
    }

    for file in item["files"]:
        if file["type"] == "uboot":
            result["uboot"] = os.path.join(CACHE_PATH, item["version"], file["name"])
        elif file["type"] == "rootfs":
            result["rootfs"] = os.path.join(CACHE_PATH, item["version"], file["name"])
        elif file["type"] == "boot":
            result["boot"] = os.path.join(CACHE_PATH, item["version"], file["name"])

    return result

def dfu_device_present():
    try:
        result = subprocess.run([os.path.join(BIN_PATH, "dfu-util.exe"), "-l"], capture_output=True, text=True)
        return "Found DFU: [1f3a:1010]" in result.stdout
    except Exception:
        return False

def wait_for_dfu():
    print("等待设备重启进入DFU模式...", end="", flush=True)
    while True:
        print(".", end="", flush=True)
        if dfu_device_present():
            print("\n抓到了!")
            break
        time.sleep(0.5)


def flash(rev, screen, files):
    with open("bootenv.txt", "wb") as f:
        f.write(f"device_rev={rev}\n".encode("utf-8"))
        f.write(f"screen={screen}\n".encode("utf-8"))
        f.write(b"\x00")
    subprocess.run([os.path.join(BIN_PATH, "xfel.exe"), "spinand", "erase", "0x100000", "0xC00000"], shell=True)
    subprocess.run([os.path.join(BIN_PATH, "xfel.exe"), "spinand", "write", "0", files["uboot"]], shell=True)
    subprocess.run([os.path.join(BIN_PATH, "xfel.exe"), "spinand", "write", "0xfa000", "bootenv.txt"], shell=True)
    subprocess.run([os.path.join(BIN_PATH, "xfel.exe"), "reset"], shell=True)
    wait_for_dfu()
    subprocess.run([os.path.join(BIN_PATH, "dfu-util.exe"), "-d" ,"1f3a:1010", "-R", "-a", "boot", "-D", files["boot"]], shell=True)
    print("烧录boot分区完成，等待2秒后开始烧录rootfs分区...")
    time.sleep(2)
    wait_for_dfu()
    subprocess.run([os.path.join(BIN_PATH, "dfu-util.exe"), "-d" ,"1f3a:1010", "-R", "-a", "rootfs", "-D", files["rootfs"]], shell=True)

def xfel_spinand_check():
    print("等待FEL模式连接....")
    while True:
        result = subprocess.run([os.path.join(BIN_PATH, "xfel.exe"), "spinand"], capture_output=True, text=True)
        if "Found spi nand flash" in result.stdout:
            print("XFEL spinand检测成功")
            break
        elif "ERROR: No FEL device found!" in result.stdout:
            print(".",end="",flush=True)
            time.sleep(0.5)
        elif "0x00000000" in result.stdout:
            print("SPINAND读取失败。先松开FEL按钮。如果你松开了还是提示这个信息，请检查nand是否虚焊。")
            print(result.stdout)
            time.sleep(1)
        else:
            print("XFEL报错！")
            print(result.stdout)
            input("按回车键退出...")
            exit(1)
            

if __name__ == "__main__":
    print(header)
    ask_for_eula()
    check_and_prompt_install_driver()
    rev, screen, manifest = get_manifest()
    files = ask_for_version_and_download_files(manifest)
    print("烧录文件已下载完成，即将开始烧录")
    print(f"uboot: {files['uboot']}")
    print(f"rootfs: {files['rootfs']}")
    print(f"boot: {files['boot']}")
    print(pre_flash_alert)
    input("按回车键开始烧录...")
    xfel_spinand_check()
    flash(rev, screen, files)
    print("烧录完成，请等待设备重启...")
    input("按回车键退出...")

