# AI WORKS MARKETING V2.0 FREE CLOUD

무료 베타용 실제 웹 프로젝트. 정적 페이지와 Cloudflare Pages Functions(Workers 런타임), Supabase Auth/Postgres를 연결합니다. VPS·유료 도메인·AI API 불필요. 배포 및 계정 설정은 아직 수행하지 않았습니다.

## 1. 로컬 체험 (선택)
Windows PowerShell에서 ZIP을 Downloads에 풀고:
```
cd "$HOME\Downloads\AI_WORKS_MARKETING_V2.0"
python -m http.server 8000 --directory public
```
http://localhost:8000 접속 → 체험 화면 보기. 체험 데이터는 메모리에만 저장되며 새로고침하면 사라집니다. 실제 인증에는 아래 클라우드 설정이 필요합니다. 브라우저만으로 사용하며 Python은 선택적인 로컬 미리보기 용도입니다.

## 2. Supabase 무료 프로젝트
https://supabase.com/dashboard 에서 Free 조직 및 프로젝트 생성. 프로젝트 DB 암호는 안전하게 보관하고 소스에 넣지 마세요. SQL Editor에서 `supabase/schema.sql` 전체를 한 번 실행합니다. 기존 프로젝트에 실행하지 말고 새 프로젝트를 사용하세요. 프로젝트 Settings/API Keys에서 프로젝트 URL(https://...supabase.co)과 `sb_publishable_` 키를 확보합니다. secret/service_role 키는 사용하지 않습니다.

## 3. GitHub 저장소 생성 및 Cloudflare Pages
GitHub에서 비공개 신규 저장소 `aiworks-marketing` 생성. ZIP 안의 프로젝트 폴더 내용(폴더 자체가 아니라 그 안의 파일과 하위 폴더)을 저장소 루트에 업로드/커밋하세요. `.gitignore` 포함 권장. `legacy`는 이전 데스크톱 소스 백업이며 배포 출력에 포함되지 않습니다. 고객 DB, 인증 키, 영상은 GitHub에 올리지 않습니다.
https://dash.cloudflare.com/ → Workers & Pages → Create → Pages → Connect to Git (UI 명칭은 바뀔 수 있음). GitHub 저장소 선택. 프로젝트 이름 `aiworks-marketing` (사용 가능 여부에 따라 변경). Production branch main, Framework preset None, Build command 비움, Build output directory `public`, Root directory 저장소 루트. Pages Functions는 루트 `functions/`에서 자동 탐지됩니다. Free 사용, 유료 플랜 선택하지 않기.
설정 Variables and Secrets에서 Production 환경 변수 `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` 입력. Preview 환경은 별도 테스트 DB 사용 또는 미설정 유지. 변경 후 재배포. 실제 발급된 https://<프로젝트>.pages.dev 확인. `/api/health`가 status ok, `/api/config`가 configured true인지 확인. config는 공개용 키만 반환하도록 구현되어 있습니다. 공개용 키의 보안은 RLS에 의존합니다.

## 4. 인증 및 운영자 연결
Supabase Authentication → URL Configuration → Site URL에 실제 pages.dev 주소 입력, Redirect URLs에 같은 주소(끝 / 포함) 추가. Email provider 활성화, Confirm email 유지. 기본 SMTP는 프로젝트 팀의 허용된 주소 위주로 제한되므로 초기에는 본인 계정만 테스트하세요. 공개 고객 가입은 적절한 SMTP 및 정책/남용 방지 준비 후 열어야 합니다. 이메일 확인 링크는 홈으로 돌아오며 이후 이메일/비밀번호로 로그인합니다. 비밀번호 재설정은 V2.0 화면 미지원, 초기 테스트 계정은 Supabase 운영자 절차로 관리하세요.
사이트에서 회원가입하고 이메일 확인 후 `supabase/admin.sql`의 REPLACE_WITH_YOUR_EMAIL을 본인 확인된 계정 이메일로 바꾼 뒤 SQL Editor에서 실행. 로그아웃 및 재로그인하면 운영자 관리 탭과 AI PICKSTER 브랜드가 표시됩니다. 운영자는 전체 브랜드/기획 조회만 가능하며 수정/삭제는 소유자 본인만 가능합니다. 일반 계정은 자기 데이터만 읽고 수정합니다. 운영자 역할은 클라이언트에서 부여할 수 없습니다. 조회는 최근 최대 500개씩. 실제 공개 전 두 개의 테스트 계정으로 상호 접근 거부 테스트 필수.

## 5. 동작 확인
로그인 → AI PICKSTER 확인 → 콘텐츠 기획 → 채널/주제 선택 → 무료 초안 생성 → 수정/저장 → 기획 보관함에서 검토 완료/예정일 변경 → 로그아웃/로그인 후 유지 확인. 일반 고객 계정으로 운영자 메뉴와 다른 고객 데이터 접근이 거부되는지 확인. 인증 세션은 메모리만 사용하므로 새로고침하면 재로그인 필요. 긴 작업 후 토큰 만료 시 재로그인 필요. 자동 갱신 미구현.

## 6. 기능과 제한
V1.7 전체 원본을 legacy/에 보존. core.py의 기본 브랜드/기획, advanced.py의 채널별 대본/태그, posts.py의 UTM 로직을 JS로 이식(완전 동일 출력은 아님). 나머지 Python 영상/음성/OAuth 모듈은 웹 통합 전이며 데스크톱에서 기존처럼 사용. SQLite DB 자동 이전은 미구현. 현재 웹 기능은 브랜드 CRUD, 채널별 규칙 기반 대본/게시 문구/UTM, 기획 CRUD, 검토 상태 및 수동 예정일, TXT 및 복사, 운영자 읽기 전용 조회, 이메일 회원가입/로그인. 실제 AI 추론, 이미지/MP4 업로드·저장, 예약 실행, SNS API, 결제 미포함. 무료 프로젝트는 활동 부족 시 정지될 수 있고 영상 인코딩은 무료 Workers CPU 제한에 적합하지 않습니다. 초기 추가 고정비 0원 목표이며 한도 내에서만 사용하고 자동 유료 업그레이드하지 않습니다.

## 7. 테스트
Node 22에서 `npm test` (외부 패키지 없음). TEST_RESULTS.txt 참고. Chromium 브라우저 테스트는 실행 환경의 ERR_BLOCKED_BY_ADMINISTRATOR 정책으로 중단되었습니다. 사용자 브라우저에서 확인해야 합니다. Cloudflare 배포·Supabase 인증·SQL 정책 실서버 테스트는 아직 수행하지 않았습니다. 공개 전 개인정보 처리방침(운영자 연락처, 보존/삭제 정책 포함), 계정 복구, 이용약관 및 SMTP를 준비하세요. 무료 베타는 내부 테스트용입니다.
