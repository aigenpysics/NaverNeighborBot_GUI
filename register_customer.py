# register_customer.py
# ---------------------------------------------------------------------------
# 관리자용 단독 스크립트. 신규 고객을 MongoDB Atlas 에 등록한다.
# 이 파일은 배포 exe 에 포함되지 않는다 (main.spec 에 없음). 개발자가 직접 실행.
#
# 실제 스키마: time = 단일 만료 datetime (start/end 없음).
#
# 사용법:
#   .venv312\Scripts\python.exe register_customer.py
#       → 기본값 sun1358 / 1358 / 만료 = 지금부터 1년
#   .venv312\Scripts\python.exe register_customer.py <ID> <PW> [YEARS] [EMAIL]
#       → 예: register_customer.py hong 1234 3   (3년 사용권)
#   .venv312\Scripts\python.exe register_customer.py <ID> <PW> 2027-12-31 [EMAIL]
#       → 3번째 인자가 날짜면 그 날짜를 만료시각으로 사용
#
# 멱등: 같은 ID 가 이미 있으면 삽입하지 않고 "이미 존재" 출력.
# ---------------------------------------------------------------------------

import sys

import ClientDatabase

# 이번 작업 기본값 (고객 sun1358, 1년 사용권)
DEFAULT_ID = "sun1358"
DEFAULT_PW = "1358"
DEFAULT_YEARS = 1
DEFAULT_EMAIL = ""


def main(argv):
    ID = argv[1] if len(argv) > 1 else DEFAULT_ID
    PW = argv[2] if len(argv) > 2 else DEFAULT_PW

    years = DEFAULT_YEARS
    expiry = None
    third = argv[3] if len(argv) > 3 else None
    if third is not None:
        if third.isdigit():
            years = int(third)
        else:
            expiry = third  # 'YYYY-MM-DD' 등 날짜 문자열 → 만료시각
    email = argv[4] if len(argv) > 4 else DEFAULT_EMAIL

    desc = ("만료=%s" % expiry) if expiry else ("사용연수=%d년" % years)
    print("등록 시도: ID=%s PW=%s %s email=%r" % (ID, PW, desc, email))
    try:
        status, _id = ClientDatabase.add_client(
            ID, PW, email=email, years=years, expiry=expiry
        )
    except ClientDatabase.DBUnavailableError as e:
        print("실패: DB 에 연결할 수 없습니다 -> %s" % e)
        return 1
    except ValueError as e:
        print("실패: %s" % e)
        return 1

    if status == "inserted":
        print("성공: '%s' 신규 등록 완료 (_id=%s)" % (ID, _id))
    elif status == "exists":
        print("이미 존재: '%s' 는 이미 등록되어 있습니다 (_id=%s). 삽입 안 함."
              % (ID, _id))
    else:
        print("알 수 없는 결과: %s" % status)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
