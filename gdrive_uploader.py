#!/usr/bin/env python3
"""
Google Drive 上传工具
用于将视频文件自动上传到 Google Drive
"""

import os
import sys
import pickle
import logging
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)

SCOPES = ['https://www.googleapis.com/auth/drive.file']
TOKEN_PATH = Path.home() / '.gdrive_token.pickle'
CREDENTIALS_PATH = Path(__file__).parent / 'credentials.json'


class GoogleDriveUploader:
    """Google Drive 上传器"""

    def __init__(self, credentials_file: str = None):
        self.credentials_file = credentials_file or str(CREDENTIALS_PATH)
        self.service = None
        self.folder_cache = {}

    def authenticate(self) -> bool:
        """认证 Google 账号"""
        logger.info("开始 Google Drive 认证...")

        creds = None

        if TOKEN_PATH.exists():
            logger.info("加载已有 token...")
            with open(TOKEN_PATH, 'rb') as token:
                creds = pickle.load(token)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                logger.info("刷新 token...")
                creds.refresh(Request())
            else:
                if not Path(self.credentials_file).exists():
                    logger.error(f"凭据文件不存在: {self.credentials_file}")
                    logger.info("请先下载 credentials.json 文件")
                    return False

                logger.info("启动浏览器进行 OAuth 授权...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, SCOPES)
                creds = flow.run_local_server(port=0)

            with open(TOKEN_PATH, 'wb') as token:
                pickle.dump(creds, token)
                logger.info("Token 已保存")

        try:
            self.service = build('drive', 'v3', credentials=creds)
            logger.info("✅ Google Drive 认证成功!")
            return True
        except Exception as e:
            logger.error(f"❌ 认证失败: {e}")
            return False

    def create_folder(self, folder_name: str, parent_id: str = None) -> str:
        """创建文件夹，返回 folder_id"""
        if folder_name in self.folder_cache:
            return self.folder_cache[folder_name]

        logger.info(f"创建文件夹: {folder_name}")

        file_metadata = {
            'name': folder_name,
            'mimeType': 'application/vnd.google-apps.folder'
        }

        if parent_id:
            file_metadata['parents'] = [parent_id]

        try:
            folder = self.service.files().create(
                body=file_metadata,
                fields='id'
            ).execute()

            folder_id = folder.get('id')
            self.folder_cache[folder_name] = folder_id
            logger.info(f"✅ 文件夹创建成功: {folder_id}")
            return folder_id

        except HttpError as e:
            logger.error(f"❌ 创建文件夹失败: {e}")
            return None

    def find_folder(self, folder_name: str) -> str:
        """查找已存在的文件夹"""
        results = self.service.files().list(
            q=f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false",
            spaces='drive',
            fields='files(id, name)'
        ).execute()

        folders = results.get('files', [])

        if folders:
            folder_id = folders[0]['id']
            self.folder_cache[folder_name] = folder_id
            return folder_id

        return None

    def upload_file(
        self,
        file_path: str,
        folder_name: str = None,
        folder_id: str = None
    ) -> str:
        """上传文件"""
        if not self.service:
            logger.error("请先调用 authenticate()")
            return None

        file_path = Path(file_path)
        if not file_path.exists():
            logger.error(f"文件不存在: {file_path}")
            return None

        file_size = file_path.stat().st_size
        logger.info(f"上传文件: {file_path.name} ({file_size / 1024 / 1024:.2f} MB)")

        file_metadata = {'name': file_path.name}

        parent_id = folder_id
        if folder_name and not parent_id:
            parent_id = self.find_folder(folder_name)
            if not parent_id:
                parent_id = self.create_folder(folder_name)

        if parent_id:
            file_metadata['parents'] = [parent_id]

        media = MediaFileUpload(
            file_path,
            resumable=True,
            chunksize=1024 * 1024 * 10
        )

        try:
            request = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, webContentLink'
            )

            progress = 0
            while progress is not None:
                progress, status, done = media.transept_chunk_upload(
                    request, progress, 1024 * 1024 * 10
                )

                if progress:
                    percent = int(progress / file_size * 100)
                    if percent % 20 == 0:
                        logger.info(f"📤 上传进度: {percent}%")

            file = request.execute()
            file_id = file.get('id')
            web_link = file.get('webContentLink')

            logger.info(f"✅ 上传成功!")
            logger.info(f"   文件ID: {file_id}")
            logger.info(f"   下载链接: {web_link}")

            return file_id

        except HttpError as e:
            logger.error(f"❌ 上传失败: {e}")
            return None

    def upload_directory(
        self,
        dir_path: str,
        folder_name: str = None,
        extensions: tuple = ('.mp4', '.avi', '.mkv', '.mov')
    ) -> list:
        """上传目录下的所有视频文件"""
        dir_path = Path(dir_path)

        if not dir_path.exists():
            logger.error(f"目录不存在: {dir_path}")
            return []

        parent_folder = folder_name or dir_path.name

        files = []
        for ext in extensions:
            files.extend(dir_path.glob(f"*{ext}"))
            files.extend(dir_path.glob(f"**/*{ext}"))

        if not files:
            logger.warning(f"未找到视频文件: {extensions}")
            return []

        folder_id = self.create_folder(parent_folder)

        uploaded = []
        for file in files:
            file_id = self.upload_file(str(file), folder_id=folder_id)
            if file_id:
                uploaded.append({
                    'file': str(file),
                    'id': file_id
                })

        logger.info(f"✅ 共上传 {len(uploaded)} 个文件")
        return uploaded

    def list_files(self, folder_name: str = None) -> list:
        """列出文件"""
        if not self.service:
            logger.error("请先调用 authenticate()")
            return []

        query = "trashed=false"
        if folder_name:
            folder_id = self.find_folder(folder_name)
            if folder_id:
                query = f"'{folder_id}' in parents and trashed=false"

        results = self.service.files().list(
            q=query,
            pageSize=100,
            fields='files(id, name, mimeType, size, webContentLink)'
        ).execute()

        return results.get('files', [])

    def make_public(self, file_id: str) -> str:
        """设置文件为公开访问"""
        try:
            self.service.permissions().create(
                fileId=file_id,
                body={'type': 'anyone', 'role': 'reader'}
            ).execute()

            file = self.service.files().get(
                fileId=file_id,
                fields='webContentLink'
            ).execute()

            return file.get('webContentLink')

        except HttpError as e:
            logger.error(f"❌ 设置公开失败: {e}")
            return None


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Google Drive 上传工具")
    parser.add_argument("--file", "-f", help="上传单个文件")
    parser.add_argument("--dir", "-d", help="上传整个目录")
    parser.add_argument("--folder", help="目标文件夹名称")
    parser.add_argument("--public", "-p", action="store_true", help="设置公开访问")

    args = parser.parse_args()

    uploader = GoogleDriveUploader()

    if not uploader.authenticate():
        print("\n❌ 认证失败!")
        print("\n请先设置 credentials.json:")
        print("1. 访问 https://console.cloud.google.com")
        print("2. 创建项目 → 启用 Drive API")
        print("3. 创建 OAuth 2.0 凭据 → 下载 credentials.json")
        print(f"4. 把 credentials.json 放到: {CREDENTIALS_PATH}")
        sys.exit(1)

    if args.file:
        file_id = uploader.upload_file(args.file, folder_name=args.folder)

        if file_id and args.public:
            link = uploader.make_public(file_id)
            if link:
                print(f"\n🔗 公开链接: {link}")

    elif args.dir:
        uploaded = uploader.upload_directory(args.dir, folder_name=args.folder)

        if args.public:
            print("\n🔗 公开链接:")
            for item in uploaded:
                link = uploader.make_public(item['id'])
                if link:
                    print(f"  {item['file']}: {link}")

    else:
        files = uploader.list_files()
        print(f"\n📁 Drive 文件列表 ({len(files)} 个文件):")
        for f in files:
            print(f"  {f['name']} ({f.get('size', 0) or 0} bytes)")


if __name__ == "__main__":
    main()
