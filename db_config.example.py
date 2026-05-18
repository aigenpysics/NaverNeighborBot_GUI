# db_config.example.py
# ---------------------------------------------------------------------------
# 사용법:
#   1) 이 파일을 같은 폴더에 db_config.py 라는 이름으로 복사합니다.
#   2) MONGO_URI 를 실제 MongoDB Atlas 연결 문자열로 채웁니다.
#   3) db_config.py 는 절대 git 에 커밋하지 마세요. (.gitignore 에 등록되어 있음)
#
# 보안 주의:
#   - 이 앱은 PyInstaller 로 빌드되어 고객 PC 에 배포됩니다.
#     배포된 exe 안의 연결 URI 는 추출될 수 있습니다 (thick client 의 구조적 한계).
#   - 따라서 exe 에 들어가는 계정은 DB "Client" 에 대해 read 권한만 가진
#     최소권한 전용 Atlas 계정을 사용하세요.
#   - 고객 등록(쓰기)은 register_customer.py 에서만, 별도의 관리자 자격으로 수행하고
#     그 관리자 URI 는 exe 에 포함시키지 마세요.
#   - Atlas Network Access 는 고객이 임의 IP 이므로 0.0.0.0/0 허용이 불가피합니다.
#     최소권한 계정 + 강력한 비밀번호로 통제하세요.
# ---------------------------------------------------------------------------

MONGO_URI = "mongodb+srv://<user>:<pass>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority"
DB_NAME = "Client"
COLLECTION_NAME = "User_Datas"
