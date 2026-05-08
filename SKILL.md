# Google Drive 存储技能 - SKILL.md

## 🎯 技能目标
将文件自动上传到 Google Drive，实现云端存储和共享。

## 🔧 功能特性
- ✅ 自动认证 Google 账号
- ✅ 上传单个文件
- ✅ 批量上传目录
- ✅ 自动创建文件夹
- ✅ 生成公开下载链接
- ✅ 支持断点续传

## 📂 目录结构

```
google-drive-tool/
├── gdrive_uploader.py    # 上传工具
├── credentials.json      # OAuth 凭据 (需下载)
├── SKILL.md             # 本文件
└── requirements.txt     # 依赖
```

## 🚀 快速开始

### 第一步：配置 Google Drive API

1. 访问 https://console.cloud.google.com
2. 创建新项目或选择已有项目
3. 启用 **Drive API**:
   - 搜索 "Google Drive API"
   - 点击 "Enable"

4. 创建 OAuth 2.0 凭据:
   - 进入 "APIs & Services" → "Credentials"
   - 点击 "Create Credentials" → "OAuth client ID"
   - Application type: "Desktop app"
   - 下载 JSON 文件

5. 重命名下载的文件为 `credentials.json`
6. 放到项目根目录

### 第二步：安装依赖

```bash
pip install -r requirements.txt
```

### 第三步：认证并上传

```bash
# 单文件上传
python gdrive_uploader.py --file ./video.mp4

# 目录批量上传
python gdrive_uploader.py --dir ./videos --folder "桃运无双视频"

# 设置公开访问
python gdrive_uploader.py --file ./video.mp4 --public
```

## 📖 API 使用示例

### Python 代码调用

```python
from gdrive_uploader import GoogleDriveUploader

# 创建上传器
uploader = GoogleDriveUploader()

# 认证 (会自动打开浏览器)
uploader.authenticate()

# 上传文件
file_id = uploader.upload_file(
    "video.mp4",
    folder_name="桃运无双视频"
)

# 设置公开访问并获取链接
if file_id:
    link = uploader.make_public(file_id)
    print(f"下载链接: {link}")
```

### 上传到指定文件夹

```python
# 方式1: 使用文件夹名称
uploader.upload_file("video.mp4", folder_name="AI视频")

# 方式2: 使用文件夹ID
uploader.upload_file("video.mp4", folder_id="abc123xyz")
```

### 批量上传

```python
# 上传目录下所有视频
uploaded = uploader.upload_directory(
    "./output/videos",
    folder_name="桃运无双"
)

print(f"上传了 {len(uploaded)} 个文件")
```

## 🛠️ 与小说转视频系统集成

### 自动上传生成的视频

```python
# 在 novel_to_video.py 末尾添加

from gdrive_uploader import GoogleDriveUploader

# 生成视频后
video_path = generator.run(prompt)

if video_path:
    uploader = GoogleDriveUploader()
    uploader.authenticate()

    file_id = uploader.upload_file(
        video_path,
        folder_name="桃运无双_自动生成"
    )

    if file_id:
        link = uploader.make_public(file_id)
        print(f"视频已上传: {link}")
```

## 🔐 安全说明

1. **credentials.json** 包含敏感信息，不要上传到 GitHub
2. **token.pickle** 自动生成的认证文件，安全存储
3. 定期检查 Google 账号的已授权应用

## 📊 免费额度

| 项目 | 限制 |
|------|------|
| 存储 | 15GB (Google Drive 免费版) |
| 单文件 | 5TB |
| 上传频率 | 无限制 |

## ⚠️ 常见问题

### Q: 认证失败怎么办？
A: 确保 credentials.json 文件正确，并检查 Drive API 是否已启用

### Q: 如何查看已上传的文件？
A: 访问 https://drive.google.com 或运行 `python gdrive_uploader.py --dir .`

### Q: 如何分享给朋友？
A: 使用 `--public` 参数，或在 Google Drive 中右键文件 → "获取链接"

## 🎯 进阶用法

### 定时备份

```bash
# crontab -e
0 2 * * * python /path/to/gdrive_uploader.py --dir ./backups
```

### 多账号切换

```python
# 使用不同的凭据文件
uploader1 = GoogleDriveUploader("credentials1.json")
uploader2 = GoogleDriveUploader("credentials2.json")
```
