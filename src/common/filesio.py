# =================================== #
# @Author: Fantasy_Silence            #
# @Time: 2026-11-22                   #
# @IDE: Visual Studio Code & PyCharm  #
# @Python: 3.12.7                     #
# =================================== #
# @Description: 这是一个文件IO流类，用于文件读取与保存 #
# =================================== #
"""
风格参考 Sciyardcampus_file_export/src/common/filesio.py：
类静态方法 + os.path，目录不存在时自动创建，filename 省略时返回目录本身。
"""
import os
from typing import List, Optional

from src.common import const


class FilesIO:

    """
    文件IO流，便于文件读取或保存时自动获取文件路径
    """

    @staticmethod
    def root() -> str:
        """仓库根目录（由本文件位置上溯：src/common -> src -> 根）"""
        common_path = os.path.dirname(os.path.abspath(__file__))
        src_path = os.path.dirname(common_path)
        return os.path.dirname(src_path)

    @staticmethod
    def rosterDir() -> str:
        """名单目录：resources/tables"""
        folder = os.path.join(FilesIO.root(), "resources", const.TABLE_DIR_NAME)
        if not os.path.exists(folder):
            os.makedirs(folder)
        return folder

    @staticmethod
    def rosterFiles() -> List[str]:
        """名单目录下所有 xlsx（排除 Excel 打开时产生的 ~$ 锁文件），按文件名排序"""
        folder = FilesIO.rosterDir()
        names = sorted(
            name for name in os.listdir(folder)
            if name.lower().endswith(const.ROSTER_SUFFIX)
            and not name.startswith(const.LOCK_PREFIX)
        )
        return [os.path.join(folder, name) for name in names]

    @staticmethod
    def tempDir() -> str:
        """中间产物目录：.temp"""
        folder = os.path.join(FilesIO.root(), ".temp")
        if not os.path.exists(folder):
            os.makedirs(folder)
        return folder

    @staticmethod
    def pngDir() -> str:
        """图表输出目录：resources/pngs"""
        folder = os.path.join(FilesIO.root(), "resources", const.PNG_DIR_NAME)
        if not os.path.exists(folder):
            os.makedirs(folder)
        return folder

    @staticmethod
    def recordFile(filename: Optional[str] = None) -> str:
        """临时表格：.temp/scores.csv（filename 可换成别的名字）"""
        if filename is None:
            filename = const.RECORD_FILE_NAME
        return os.path.join(FilesIO.tempDir(), filename)
