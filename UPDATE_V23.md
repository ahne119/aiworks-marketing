# V2.3 무료 클라우드 업데이트

기존 V2.2 Supabase/Cloudflare/GitHub 프로젝트를 사용합니다. V1.7 원본은 legacy에 보존합니다. 추가 VPS, 도메인, AI API는 필요하지 않습니다. 실제 생성형 AI 대신 기존 규칙 기반 엔진의 서버 SQL 버전을 이용합니다. 30초 정보 전달형 초안이며 사실 검증·영상 생성·SNS 발행은 하지 않습니다.

## 순서
1. 기존 DB와 GitHub 커밋을 백업하고 `supabase/upgrade_v23.sql` 전체를 Supabase SQL Editor에서 실행. 기존 schema/admin/upgrade_v22 재실행 금지.
2. `supabase/test_v23.sql` 전체를 새 쿼리에서 실행하여 PASS 확인. 테스트 변경은 롤백됩니다. 기존 예약 작업과 동시에 실행하면 테스트가 잠금 때문에 실패할 수 있으니 다시 확인합니다. 이 검증은 실제 고객별 RLS 테스트를 대체하지 않습니다. 기존 `verify_rls_v22.sql`은 별도의 일반 계정 2개가 필요합니다.
3. GitHub 저장소 루트에 `public`, `functions`, `supabase`, `tests`, `package.json`, `UPDATE_V23.md` 파일/폴더를 덮어 업로드. ZIP 자체나 외부 폴더를 올리지 않습니다. 민감한 파일 금지. Cloudflare 자동 배포 확인 후 `/api/health`에서 version 2.3 확인.
4. `supabase/enable_cron_v23.sql` 실행. 기존 이름 aiworks-v22-prepare를 그대로 재사용하므로 별도 작업을 만들지 않습니다. 기존 작업 소유자인 postgres로 실행합니다.
5. `supabase/verify_v23.sql`의 각 SELECT를 별도로 실행해 job command가 generate_due_v23()인지, active=true인지 확인하고 실행 기록 확인. 작업은 매시 00/15/30/45분에 진행. 예정일이 아직 미래이면 생성 기록이 없는 것이 정상입니다.
6. 마케팅 전략에서 자동 초안 제작 허용 확인. 기존 26개 일정 유지. 예정 시간이 지나면 최대 20개씩 자동 생성하여 기획 보관함에 검토 대기로 저장. 이미 같은 소유자/브랜드/채널/주제/날짜의 기획이 있다면 기존 기획 유지. 자동 작업 중복은 잠금 및 일정별 기록으로 방지. 수동 동시 생성까지 완전히 막지는 않음. 실패는 15분 간격 최대 3회 시도 후 기록 유지. 실패 코드만 저장. 삭제한 기획은 자동 재생성하지 않음.
7. 자동 제작 기록 메뉴 및 기획 보관함 확인. 메뉴 이동시 서버 데이터를 다시 읽음. 기존 일정은 수정하지 않아도 됨.

## 중단/복구
V2.3 생성 중지 및 V2.2 상태 변경 방식 복구: `select cron.schedule('aiworks-v22-prepare','*/15 * * * *','select public.prepare_due_v22();');` 실행. 이미 생성된 기획은 삭제되지 않음. 웹 코드 롤백은 GitHub 이전 커밋으로 진행. DB 신규 테이블을 삭제할 필요 없음.

## 검증 범위
기존 Node 테스트 16개 통과. JS 문법 검사 통과. PostgreSQL 서버 및 실제 브라우저/클라우드 테스트는 여기서 수행하지 못했음. SQL 검증 스크립트를 제공하며 실제 적용 및 권한 검증 필수. 무료 플랜 사용량 및 프로젝트 중지 조건 적용.
