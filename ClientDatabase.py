# ClientDatabase.py
# ---------------------------------------------------------------------------
# MongoDB Atlas 기반 고객(라이선스) 인증 모듈.
#
# 실제 Atlas 스키마 (DB "Client" / Collection "User_Datas"):
#   { "_id": ObjectId, "ID": <로그인아이디>, "password": <평문 비밀번호>,
#     "email": <이름/메모, 빈 값 가능>, "time": <사용기간/만료일 관리용 객체> }
#
# 주의:
#   - 비밀번호는 기존 문서가 평문이라 평문 그대로 비교한다.
#     (해시를 쓰면 기존 고객 전원 로그인 실패하므로 변경 금지. 위험은 문서화.)
#   - 연결 URI 는 db_config.py 에 두며 git 에 커밋하지 않는다.
#   - 배포 exe 안의 URI 는 추출 가능 → exe 용 계정은 read 최소권한으로.
# ---------------------------------------------------------------------------

from datetime import datetime, date

try:
    from db_config import MONGO_URI, DB_NAME, COLLECTION_NAME
    _CONFIG_OK = True
    _CONFIG_ERR = None
except ImportError as e:  # db_config.py 누락 시
    MONGO_URI = DB_NAME = COLLECTION_NAME = None
    _CONFIG_OK = False
    _CONFIG_ERR = e


class DBUnavailableError(Exception):
    """DB 연결 불가(네트워크/서버 장애 또는 설정 누락). '비번 틀림'과 구분용."""


# 지연 생성 싱글톤 커넥션 ------------------------------------------------------
_client = None
_collection = None


def _get_collection():
    """MongoClient 를 최초 1회만 생성. 실패 시 DBUnavailableError."""
    global _client, _collection

    if not _CONFIG_OK:
        raise DBUnavailableError(
            "db_config.py 를 찾을 수 없습니다. db_config.example.py 를 복사해 "
            "db_config.py 를 만들고 MONGO_URI 를 채우세요. (%s)" % _CONFIG_ERR
        )

    if _collection is not None:
        return _collection

    try:
        from pymongo import MongoClient
        _client = MongoClient(
            MONGO_URI,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
            socketTimeoutMS=5000,
        )
        _collection = _client[DB_NAME][COLLECTION_NAME]
        return _collection
    except Exception as e:
        raise DBUnavailableError("MongoDB 연결 실패: %s" % e)


# time(만료시각) 처리 ---------------------------------------------------------
# Step 0(inspect_sample)으로 확인한 실제 스키마:
#   time = 단일 datetime (BSON Date). 그 시각이 "라이선스 만료시각"이다.
#   start/end 같은 dict 가 아니다. 기존 문서들은 보통 가입시점 + 1년(또는
#   장기 계정은 +100년) 으로 저장되어 있고, 한국 시간(KST, UTC+9) 의
#   벽시계 값을 naive datetime 으로 저장하는 관행이다.
#   (pymongo 기본은 naive datetime 반환 → 저장된 숫자 그대로 비교한다.)

from datetime import timedelta

_KST_OFFSET = timedelta(hours=9)


def _now_kst_naive():
    """현재 시각을 KST 벽시계 기준 naive datetime 으로."""
    return datetime.utcnow() + _KST_OFFSET


def _expiry_from(time_value):
    """문서의 time 값(만료시각). datetime 이면 그대로, 아니면 None."""
    if isinstance(time_value, datetime):
        return time_value
    if isinstance(time_value, str):
        s = time_value.strip()
        if s:
            try:
                return datetime.fromisoformat(s.replace("Z", "+00:00"))
            except ValueError:
                for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S",
                            "%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d"):
                    try:
                        return datetime.strptime(s, fmt)
                    except ValueError:
                        continue
    return None


# 공개 API --------------------------------------------------------------------
def authenticate(ID, password):
    """
    반환:
      "ok"       - 인증 성공 & 사용기간 유효(또는 만료일 판정 불가 → 통과)
      "expired"  - 인증 성공했으나 사용기간 만료
      "invalid"  - 아이디/비밀번호 불일치
    예외:
      DBUnavailableError - 네트워크/서버/설정 문제
    """
    collection = _get_collection()
    try:
        from pymongo.errors import (
            ServerSelectionTimeoutError,
            ConnectionFailure,
            PyMongoError,
        )
        try:
            user = collection.find_one({"ID": ID, "password": password})
        except (ServerSelectionTimeoutError, ConnectionFailure) as e:
            raise DBUnavailableError("DB 응답 없음: %s" % e)
        except PyMongoError as e:
            raise DBUnavailableError("DB 오류: %s" % e)
    except ImportError:
        # pymongo.errors import 실패 시 광범위 처리
        try:
            user = collection.find_one({"ID": ID, "password": password})
        except Exception as e:
            raise DBUnavailableError("DB 오류: %s" % e)

    if not user:
        return "invalid"

    expiry = _expiry_from(user.get("time"))
    if expiry is None:
        # time 해석 불가 → 기존 고객 보호 위해 통과 (경고만)
        print("[ClientDatabase] 경고: time 값을 해석하지 못해 통과 처리. "
              "time=%r" % (user.get("time"),))
        return "ok"

    if expiry < _now_kst_naive():
        return "expired"
    return "ok"


def _add_years(dt, years):
    """dt 에 years 년 더하기 (2/29 → 2/28 보정)."""
    try:
        return dt.replace(year=dt.year + years)
    except ValueError:
        return dt.replace(year=dt.year + years, day=28)


def add_client(ID, password, email="", years=1, expiry=None):
    """
    신규 고객 1명 삽입 (멱등). 기존 스키마대로 time = 단일 만료 datetime.
      years  : 사용 연수 (기본 1년). expiry 가 주어지면 무시.
      expiry : datetime / 'YYYY-MM-DD' 문자열. 명시하면 그 시각이 만료시각.
               지정 없으면 (지금 KST) + years 년.
    반환:
      ("exists",   기존_id)   - 이미 같은 ID 존재 → 삽입 안 함
      ("inserted", 새_id)     - 삽입 성공
    예외:
      DBUnavailableError
    """
    collection = _get_collection()

    try:
        existing = collection.find_one({"ID": ID})
    except Exception as e:
        raise DBUnavailableError("DB 조회 실패: %s" % e)
    if existing:
        return ("exists", existing.get("_id"))

    if expiry is None:
        expiry_dt = _add_years(_now_kst_naive(), years)
    else:
        expiry_dt = _expiry_from(expiry)
        if expiry_dt is None:
            raise ValueError("expiry 형식을 해석할 수 없습니다: %r" % (expiry,))

    # 기존 문서와 동일: time = 단일 datetime (KST 벽시계, naive)
    doc = {"ID": ID, "password": password, "email": email,
           "time": expiry_dt}
    try:
        result = collection.insert_one(doc)
    except Exception as e:
        raise DBUnavailableError("DB 삽입 실패: %s" % e)
    return ("inserted", result.inserted_id)


def inspect_sample():
    """Step 0 디버그용: 컬렉션의 임의 문서 1개 반환 (time 구조 확인)."""
    collection = _get_collection()
    try:
        return collection.find_one()
    except Exception as e:
        raise DBUnavailableError("DB 조회 실패: %s" % e)
