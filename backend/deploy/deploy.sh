#!/usr/bin/env bash
# 배포: .env 생성 → 이미지 pull → DB 백업 → compose up → /health 확인 → 실패 시 이전 태그로 롤백.
# 환경 변수: API_IMAGE(ghcr.io/소유자/저장소-api), IMAGE_TAG, ENV_FILE(.env 전체 내용, GitHub Secret), DEPLOY_DIR(기본 ~/suriefing)
# ENV_FILE 이 없으면 DEPLOY_DIR/.env, tunnel.env 를 그대로 쓴다 (수동 배포).
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077

DEPLOY_DIR="${DEPLOY_DIR:-$HOME/suriefing}"
: "${API_IMAGE:?API_IMAGE 가 필요하다}" "${IMAGE_TAG:?IMAGE_TAG 가 필요하다}"
mkdir -p "$DEPLOY_DIR/data" "$DEPLOY_DIR/backups"
DEPLOY_DIR="$(cd "$DEPLOY_DIR" && pwd)"
case "$DEPLOY_DIR/" in "$PWD"/*) echo "ERROR: DEPLOY_DIR($DEPLOY_DIR)이 체크아웃 폴더($PWD) 안쪽이다. 체크아웃 정리 때 지워질 수 있으니 밖의 폴더를 쓴다"; exit 1;; esac
export DEPLOY_DIR API_IMAGE IMAGE_TAG APP_UID="$(id -u)" APP_GID="$(id -g)"

if [ -n "${ENV_FILE:-}" ]; then
  # 시크릿 하나(.env 전체)를 API 용 .env 와 터널용 tunnel.env 로 나눈다 (API 컨테이너에 터널 토큰을 주지 않기 위해)
  printf '%s\n' "$ENV_FILE" | tr -d '\r' > "$DEPLOY_DIR/.env.new"
  grep -E '^TUNNEL_TOKEN=' "$DEPLOY_DIR/.env.new" > "$DEPLOY_DIR/tunnel.env" || { rm -f "$DEPLOY_DIR/.env.new"; echo "ERROR: ENV_FILE 시크릿에 TUNNEL_TOKEN=... 줄이 없다"; exit 1; }
  grep -v -E '^TUNNEL_TOKEN=' "$DEPLOY_DIR/.env.new" > "$DEPLOY_DIR/.env"
  rm -f "$DEPLOY_DIR/.env.new"
  echo "▶ ENV_FILE 시크릿 → $DEPLOY_DIR/.env, tunnel.env"
fi
for f in .env tunnel.env; do
  [ -f "$DEPLOY_DIR/$f" ] || { echo "ERROR: $DEPLOY_DIR/$f 가 없다"; exit 1; }
done

prev="$(cat "$DEPLOY_DIR/.current_tag" 2>/dev/null || true)"
echo "▶ pull :$IMAGE_TAG (이전: ${prev:-없음})"
docker compose pull

# 마이그레이션 전 DB 백업 (SQLite online backup, 최근 14개만 유지)
if [ -f "$DEPLOY_DIR/data/suriefing.db" ]; then
  docker run --rm --user "$APP_UID:$APP_GID" -v "$DEPLOY_DIR:/deploy" "$API_IMAGE:$IMAGE_TAG" python -c "
import sqlite3, time
src = sqlite3.connect('/deploy/data/suriefing.db')
dst = sqlite3.connect('/deploy/backups/suriefing-%s.db' % time.strftime('%Y%m%d-%H%M%S'))
src.backup(dst); dst.close(); src.close()"
  ls -1t "$DEPLOY_DIR"/backups/suriefing-*.db | tail -n +15 | xargs -r rm -f
  echo "▶ DB 백업 완료: $DEPLOY_DIR/backups"
fi

wait_healthy() {
  for _ in $(seq 1 30); do
    s="$(docker inspect -f '{{.State.Health.Status}}' suriefing-api 2>/dev/null || echo none)"
    [ "$s" = healthy ] && return 0
    sleep 3
  done
  return 1
}

echo "▶ compose up"
docker compose up -d --remove-orphans
if wait_healthy; then
  echo "$IMAGE_TAG" > "$DEPLOY_DIR/.current_tag"
  docker image prune -f >/dev/null
  echo "✔ 배포 완료: $IMAGE_TAG"
  exit 0
fi

echo "✘ /health 실패 — 로그:"; docker logs --tail 50 suriefing-api || true
if [ -n "$prev" ] && [ "$prev" != "$IMAGE_TAG" ]; then
  echo "▶ 롤백: $prev (마이그레이션은 되돌리지 않는다. 필요하면 $DEPLOY_DIR/backups 의 최신 백업으로 DB 복원)"
  IMAGE_TAG="$prev" docker compose up -d --remove-orphans
fi
exit 1
