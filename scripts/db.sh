#!/usr/bin/env bash
# ---
# title: db
# description: OrbStack·Podman·Docker 런타임을 자동 감지해 MySQL·PostgreSQL·MongoDB·Oracle 컨테이너를 켜고 끄고 접속하는 관리 도구
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-11-06'
# updated_date: '2026-11-06'
# ---
# ==============================================================================
# Database Container Manager (OrbStack & Podman Native Support)
# OrbStack 및 Podman(podman compose / podman-compose)을 기본 지원하며,
# 활성화된 컨테이너 런타임 엔진을 자동 감지하여 4대 DBMS를 구동합니다.
#
# 사용법:
#   ./scripts/db.sh up [서비스명...]    # 전체 또는 특정 DB 컨테이너 시작
#   ./scripts/db.sh down               # 모든 DB 컨테이너 중지
#   ./scripts/db.sh status             # 실행 상태 및 포트 확인
#   ./scripts/db.sh logs [서비스명]     # 컨테이너 로그 출력
#   ./scripts/db.sh cli <엔진명>       # 해당 DB의 대화형 CLI 접속 (mysql, postgres, mongo, oracle)
#   ./scripts/db.sh orb [start|stop|status]          # macOS OrbStack 가상화 관리
#   ./scripts/db.sh machine [start|stop|status|init] # macOS Podman 머신 관리
# ==============================================================================
set -euo pipefail
cd "$(dirname "$0")/.."  # ---- 1

# macOS 환경변수 PATH 보정 (OrbStack & Homebrew 경로 포함)
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$HOME/.orbstack/bin:$PATH"

ENGINE=""
COMPOSE_CMD=()

# 1. 런타임 엔진 감지 (OrbStack > Podman > Docker 순서)
detect_engine() {  # ---- 2
    # 1-1. OrbStack 감지 (orbctl 실행 중이거나 Docker가 OrbStack 소켓에 바인딩된 경우)
    if command -v orbctl >/dev/null 2>&1; then
        local orb_st
        orb_st=$(orbctl status 2>/dev/null || echo "Stopped")
        if [[ "$orb_st" == *"Running"* ]] || docker info 2>/dev/null | grep -qi "orbstack"; then  # ---- 3
            ENGINE="orbstack (docker compose)"
            COMPOSE_CMD=(docker compose)
            return 0
        fi
    fi

    # 1-2. Podman 감지
    if command -v podman >/dev/null 2>&1; then
        if podman compose version >/dev/null 2>&1; then
            ENGINE="podman compose"
            COMPOSE_CMD=(podman compose)
            return 0
        elif command -v podman-compose >/dev/null 2>&1; then
            ENGINE="podman-compose"
            COMPOSE_CMD=(podman-compose)
            return 0
        else
            ENGINE="podman (machine/cli)"
            COMPOSE_CMD=(podman compose)
            return 0
        fi
    fi

    # 1-3. 일반 Docker 감지
    if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
        ENGINE="docker compose"
        COMPOSE_CMD=(docker compose)
        return 0
    fi

    # 1-4. 엔진 설치는 되어 있으나 데몬이 정지된 경우 감지
    if command -v orbctl >/dev/null 2>&1; then
        ENGINE="orbstack (정지됨: ./scripts/db.sh orb start 필요)"
        COMPOSE_CMD=(docker compose)
    elif command -v podman >/dev/null 2>&1; then
        ENGINE="podman (머신 정지됨: ./scripts/db.sh machine start 필요)"
        COMPOSE_CMD=(podman compose)
    elif command -v docker >/dev/null 2>&1; then
        ENGINE="docker (데몬 정지됨)"
        COMPOSE_CMD=(docker compose)
    else
        ENGINE="none"
    fi
}

detect_engine

CMD="${1:-help}"
shift || true  # ---- 4

ensure_engine() {
    if [ "$ENGINE" = "none" ]; then
        echo "======================================================================"
        echo " ❌ [오류] OrbStack 또는 Podman 컨테이너 런타임을 찾을 수 없습니다."
        echo "======================================================================"
        echo " macOS 권장 설치 옵션:"
        echo "  [옵션 A: OrbStack - 초경량·고속 배터리 친화적 권장]"
        echo "    brew install orbstack"
        echo "    orbctl start"
        echo ""
        echo "  [옵션 B: Podman - OCI 오픈소스 루트리스 컨테이너]"
        echo "    brew install podman podman-compose"
        echo "    ./scripts/db.sh machine init"
        echo "    ./scripts/db.sh machine start"
        echo "======================================================================"
        exit 1
    fi
}

case "$CMD" in
  up)
    ensure_engine
    echo "🚀 [$ENGINE] Starting database containers via: ${COMPOSE_CMD[*]} up -d"
    "${COMPOSE_CMD[@]}" up -d "$@"  # ---- 5
    echo "✅ Databases started. Run './scripts/db.sh status' to verify."
    ;;
  down)
    ensure_engine
    echo "🛑 [$ENGINE] Stopping database containers..."
    "${COMPOSE_CMD[@]}" down
    echo "✅ Databases stopped."
    ;;
  status|ps)
    ensure_engine
    echo "📊 [$ENGINE] Container Status:"
    "${COMPOSE_CMD[@]}" ps
    ;;
  logs)
    ensure_engine
    "${COMPOSE_CMD[@]}" logs -f "$@"
    ;;
  orb)
    if ! command -v orbctl >/dev/null 2>&1; then
        echo "❌ OrbStack CLI(orbctl)가 설치되어 있지 않습니다. (brew install orbstack)" >&2
        exit 1
    fi
    SUB_CMD="${1:-status}"
    case "$SUB_CMD" in
      start)
        echo "🚀 Starting OrbStack..."
        orbctl start
        ;;
      stop)
        echo "🛑 Stopping OrbStack..."
        orbctl stop
        ;;
      status)
        orbctl status
        ;;
      restart)
        echo "🔄 Restarting OrbStack..."
        orbctl restart
        ;;
      *)
        echo "사용법: ./scripts/db.sh orb [start|stop|status|restart]"
        ;;
    esac
    ;;
  machine)
    if ! command -v podman >/dev/null 2>&1; then
        echo "❌ podman CLI가 설치되어 있지 않습니다. (brew install podman podman-compose)" >&2
        exit 1
    fi
    SUB_CMD="${1:-status}"
    case "$SUB_CMD" in
      start)
        echo "🚀 Starting Podman Machine..."
        podman machine start
        ;;
      stop)
        echo "🛑 Stopping Podman Machine..."
        podman machine stop
        ;;
      status|list)
        podman machine list
        ;;
      init)
        echo "⚙️ Initializing Podman Machine (CPUs: 2, RAM: 4096MB, Disk: 50GB)..."
        podman machine init --cpus 2 --memory 4096 --disk-size 50
        ;;
      *)
        echo "사용법: ./scripts/db.sh machine [start|stop|status|init]"
        ;;
    esac
    ;;
  cli)
    ensure_engine
    TARGET="${1:-}"
    if [ -z "$TARGET" ]; then
      echo "사용법: $0 cli <mysql|postgres|mongo|oracle>" >&2
      exit 1
    fi

    case "$TARGET" in
      mysql)
        "${COMPOSE_CMD[@]}" exec -it mysql mysql -u practice -ppractice practice_db  # ---- 6
        ;;
      postgres|pg)
        "${COMPOSE_CMD[@]}" exec -it postgres psql -U postgres -d practice_db
        ;;
      mongo|mongodb)
        "${COMPOSE_CMD[@]}" exec -it mongo mongosh -u root -p root practice_db
        ;;
      oracle)
        "${COMPOSE_CMD[@]}" exec -it oracle sqlplus practice/practice@//localhost:1521/FREEPDB1
        ;;
      *)
        echo "알 수 없는 대상: $TARGET (mysql, postgres, mongo, oracle 중 선택)" >&2
        exit 1
        ;;
    esac
    ;;
  *)
    echo "======================================================================"
    echo " 🦭 Database Container Management Tool (OrbStack & Podman Native)"
    echo "======================================================================"
    echo " 감지된 엔진: $ENGINE"
    echo "----------------------------------------------------------------------"
    echo " ./scripts/db.sh up [서비스...]     # 컨테이너 시작 (mysql, postgres, mongo, oracle)"
    echo " ./scripts/db.sh down              # 컨테이너 종료"
    echo " ./scripts/db.sh status            # 실행 상태 확인"
    echo " ./scripts/db.sh logs [서비스]      # 로그 모니터링"
    echo " ./scripts/db.sh cli <엔진명>       # 대화형 DB CLI 셸 접속"
    echo " ./scripts/db.sh orb <명령>        # macOS OrbStack 관리 (start/stop/status/restart)"
    echo " ./scripts/db.sh machine <명령>    # macOS Podman Machine 관리 (start/stop/status/init)"
    echo "======================================================================"
    ;;
esac

# ======== 노트 ========
# 1 저장소 루트 기준 실행
#   설명: 어느 디렉터리에서 불러도 compose.yaml을 찾도록 스크립트 위치의 부모(저장소 루트)로 이동한다. docker compose가 현재 디렉터리의 compose 파일을 읽기 때문이다.
#   관련: compose.yaml, docker-compose.yml
# 2 런타임 감지 순서
#   설명: OrbStack, Podman, 일반 Docker 순으로 확인해 ENGINE과 COMPOSE_CMD를 채운다. 학습 환경이 macOS라서 가장 가벼운 OrbStack을 먼저 쓰고, 어느 것도 없으면 ENGINE=none으로 두어 ensure_engine이 설치 안내를 띄우게 한다.
#   관련: scripts/runner_core.py (get_compose_cmd가 같은 우선순위를 파이썬으로 다시 구현)
# 3 OrbStack 이중 판별
#   설명: orbctl status 출력이 Running이거나 docker info에 orbstack이 보이면 OrbStack으로 본다. docker가 OrbStack 소켓에 붙어 있어도 orbctl 상태가 다를 수 있어서 두 신호 중 하나만 맞아도 통과시킨다.
# 4 인자 없는 호출 허용
#   설명: set -e 아래에서 인자가 없으면 shift가 실패해 스크립트가 죽는다. CMD 기본값 help로 안내문을 보이려면 || true가 필요하다.
#   개념: set -e (명령이 실패하면 즉시 종료)
# 5 서비스명 그대로 전달
#   설명: 남은 인자를 "$@"로 compose에 넘겨 전체 또는 특정 DB(mysql, postgres, mongo, oracle)만 띄운다. 배열로 확장해 따옴표 안의 공백이 쪼개지지 않게 한다.
# 6 실습용 접속 정보
#   설명: 계정 practice와 비밀번호 practice, DB practice_db는 학습용 컨테이너 전용 값이다. 외부에 노출하는 서버에 같은 값을 쓰면 안 된다.
#   관련: compose.yaml, DATABASE_SYSTEMS.md
