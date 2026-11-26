# -*- coding: utf-8 -*-
"""实验二 CampusEvent 最终交付文件夹生成脚本。

按照提交清单.md 描述的结构，将源码、文档、测试、PPT、截图、部署脚本
与完整 Git 仓库整理为一个交付文件夹，并打包为 zip。
"""
import os
import shutil
import zipfile

SRC = r"D:\CampusEvent"
DEST_ROOT = r"C:\Users\26377\Desktop\软件工程"
PACK_NAME = "242806010125_郭子雨_实验二_CampusEvent"
DEST = os.path.join(DEST_ROOT, PACK_NAME)

# 需要排除的目录（虚拟环境、缓存、数据库等不进交付物）
EXCLUDE_DIRS = {".venv", "env_flask", "__pycache__", ".cache", ".slidep"}

def ignore_func(src_root, names):
    """过滤掉虚拟环境、缓存等目录。"""
    ignored = set()
    for name in names:
        if name in EXCLUDE_DIRS:
            ignored.add(name)
        # 排除 db 文件和本地 git 里的临时文件
        if name.endswith(".db"):
            ignored.add(name)
    return ignored

def main():
    if os.path.exists(DEST):
        shutil.rmtree(DEST)
    os.makedirs(DEST)

    # 1. 源代码目录（app.py/domain.py/repository.py/service.py/requirements/templates/static + change-v2 新增文件）
    code_dir = os.path.join(DEST, "源代码")
    os.makedirs(code_dir)
    for f in ["app.py", "domain.py", "repository.py", "service.py",
              "app_v2.py", "service_v2.py", "migrate_v2.py",
              "requirements.txt", ".gitignore"]:
        src = os.path.join(SRC, f)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(code_dir, f))
    shutil.copytree(os.path.join(SRC, "templates"), os.path.join(code_dir, "templates"))
    shutil.copytree(os.path.join(SRC, "static"), os.path.join(code_dir, "static"))

    # 2. 测试目录
    test_dir = os.path.join(DEST, "测试")
    os.makedirs(test_dir)
    shutil.copy2(os.path.join(SRC, "tests", "test_app.py"),
                 os.path.join(test_dir, "test_app.py"))
    if os.path.exists(os.path.join(SRC, "tests", "test_v2.py")):
        shutil.copy2(os.path.join(SRC, "tests", "test_v2.py"),
                     os.path.join(test_dir, "test_v2.py"))

    # 3. 文档目录（docs 下所有内容 + README + AI_DEV_LOG）
    doc_dir = os.path.join(DEST, "文档")
    os.makedirs(doc_dir)
    shutil.copytree(os.path.join(SRC, "docs"), os.path.join(doc_dir, "docs"),
                    ignore=ignore_func)
    # 复制 docs 里的文件到文档目录根下（保持提交清单里描述的扁平结构）
    for f in os.listdir(os.path.join(SRC, "docs")):
        src_f = os.path.join(SRC, "docs", f)
        if os.path.isfile(src_f):
            shutil.copy2(src_f, os.path.join(doc_dir, f))
    # screenshots 目录
    if os.path.exists(os.path.join(SRC, "docs", "screenshots")):
        shutil.copytree(os.path.join(SRC, "docs", "screenshots"),
                        os.path.join(doc_dir, "screenshots"))
    # AI_DEV_LOG
    if os.path.exists(os.path.join(SRC, "AI_DEV_LOG.md")):
        shutil.copy2(os.path.join(SRC, "AI_DEV_LOG.md"),
                     os.path.join(doc_dir, "AI_DEV_LOG.md"))

    # 4. 答辩PPT目录
    ppt_dir = os.path.join(DEST, "答辩PPT")
    os.makedirs(ppt_dir)
    shutil.copy2(os.path.join(SRC, "实验二答辩_郭子雨", "实验二答辩_郭子雨.pptx"),
                 os.path.join(ppt_dir, "实验二答辩_郭子雨.pptx"))
    for sub in ["assets", "slides"]:
        sub_src = os.path.join(SRC, "实验二答辩_郭子雨", sub)
        if os.path.exists(sub_src):
            shutil.copytree(sub_src, os.path.join(ppt_dir, sub))
    if os.path.exists(os.path.join(SRC, "实验二答辩_郭子雨", "DESIGN.md")):
        shutil.copy2(os.path.join(SRC, "实验二答辩_郭子雨", "DESIGN.md"),
                     os.path.join(ppt_dir, "DESIGN.md"))

    # 5. 部署目录
    deploy_dir = os.path.join(DEST, "部署")
    os.makedirs(deploy_dir)
    shutil.copy2(os.path.join(SRC, "deploy_to_server.py"),
                 os.path.join(deploy_dir, "deploy_to_server.py"))
    if os.path.exists(os.path.join(SRC, "deploy_v2.py")):
        shutil.copy2(os.path.join(SRC, "deploy_v2.py"),
                     os.path.join(deploy_dir, "deploy_v2.py"))

    # 6. Git仓库目录（完整 .git）
    git_dir = os.path.join(DEST, "Git仓库")
    os.makedirs(git_dir)
    shutil.copytree(os.path.join(SRC, ".git"), os.path.join(git_dir, ".git"))

    # 7. 根目录放 README.md（作为提交清单）和提交清单.md
    shutil.copy2(os.path.join(SRC, "README.md"), os.path.join(DEST, "README.md"))
    shutil.copy2(os.path.join(SRC, "提交清单.md"), os.path.join(DEST, "提交清单.md"))

    # 8. 打包 zip
    zip_path = os.path.join(DEST_ROOT, PACK_NAME + ".zip")
    if os.path.exists(zip_path):
        os.remove(zip_path)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(DEST):
            for f in files:
                full = os.path.join(root, f)
                rel = os.path.relpath(full, DEST_ROOT)
                zf.write(full, rel)

    # 统计
    total_files = sum(len(files) for _, _, files in os.walk(DEST))
    zip_size = os.path.getsize(zip_path)
    print(f"[OK] 交付文件夹: {DEST}")
    print(f"[OK] 文件总数: {total_files}")
    print(f"[OK] 打包文件: {zip_path} ({zip_size/1024/1024:.2f} MB)")

if __name__ == "__main__":
    main()
