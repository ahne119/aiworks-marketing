# AI WORKS MARKETING V1.6

독립형 Python/Tkinter 마케팅 작업실. V1.5 소스에서 기존 기능을 유지하고 SNS 게시물 탭을 추가했습니다. AI PICKSTER V8.1은 수정하지 않습니다.

## Windows 설치 (Python 3.10 이상 권장)
기존 프로그램을 종료하고 ZIP을 Downloads에 저장합니다. 아래 명령을 순서대로 실행합니다. 같은 이름의 폴더가 이미 있으면 덮어쓰지 말고 별도 위치에 압축을 해제하세요.

```powershell
cd "$HOME\Downloads"
Expand-Archive -LiteralPath "$HOME\Downloads\AI_WORKS_MARKETING_V1.6.zip" -DestinationPath "$HOME\Downloads"
cd "$HOME\Downloads\AI_WORKS_MARKETING_V1.6"
python -m pip install -r requirements.txt
```

첫 실행 전 기존 DB를 복사합니다. 기존 폴더가 이중인 경우에도 다음 명령으로 찾을 수 있습니다. 여러 개라면 실제 사용한 파일인지 확인하세요.

```powershell
Get-ChildItem "$HOME\Downloads\AI_WORKS_MARKETING_V1.5" -Recurse -Filter marketing.sqlite3 | Select-Object FullName,LastWriteTime
$old = Get-ChildItem "$HOME\Downloads\AI_WORKS_MARKETING_V1.5" -Recurse -Filter marketing.sqlite3 | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($old) { python migrate_db.py "$($old.FullName)" }
python app.py
```

DB가 이미 존재할 경우 이전 도구는 덮어쓰지 않습니다. 기존 이미지 파일은 원래 위치에 보관하세요. 기존 DB가 필요 없으면 이전을 생략합니다. run.bat으로 실행할 수도 있습니다.

## 음성·자막 탭
1. 콘텐츠 기획에서 V1.2 상세 / YouTube Shorts / 30초 / 정보 전달형을 선택하고 초안 생성.
2. 음성·자막 탭에서 현재 초안 가져오기. 이미 저장했다면 기획 보관함에서 선택 후 보관함 기획 가져오기.
3. 내레이션만 추출된 대본을 확인하고 직접 수정. 블로그 등 자동 추출 불가능한 경우 직접 입력.
4. 남성 InJoon 또는 여성 SunHi, 속도(-40~40%), 음높이(-20~20Hz) 선택. 차분한 다큐멘터리 프리셋은 속도/음높이 조절이며 별도 모델 스타일이 아닙니다. 브랜드 음성 설정 저장 가능.
5. AI 음성 생성(온라인 테스트): 대본 외부 전송 동의 후 Edge TTS로 합성. 인터넷 필요. API 키는 입력하지 않지만 비공식 서비스 연동이며 연결 또는 서비스 변경에 따른 실패 가능. 상업적 이용 권한이 확인되지 않았으므로 테스트용 음성을 공개/판매/광고에 사용하지 마세요. 공식 또는 적법하게 허가받은 음성 확보 후 보유 음성 가져오기 기능 이용.
6. 보유 음성 가져오기: MP3/WAV 등 사용 권한이 있는 파일과 해당 대본을 넣으면 로컬 FFmpeg 변환 및 자막 초안 작성. 이 경우 음성 설정은 적용되지 않고 SRT 시간은 글자 수 비례 추정이므로 수동 보정 필수.
7. 미리듣기 / 재생 중지. Windows는 winsound, Linux는 ffplay 사용. MP3/WAV/SRT 저장 버튼은 선택한 폴더에 제작 폴더 전체를 복사합니다. 기존 폴더를 덮어쓰지 않습니다.

자동 저장: `data/audio/audio_<고유ID>/narration.mp3`, `narration.wav`, `subtitles.srt`, `script.txt`, `timing.txt`. 합성 방식 SRT는 실제 PCM 구간 길이를 기준으로 생성(단어별 정밀 정렬 아님). 영상의 목표 시간과 실제 음성 길이는 다를 수 있습니다. WAV는 24kHz 16bit mono, MP3는 128kbps 설정. 브랜드 설정 및 제작 기록은 SQLite에 저장됩니다. 이전/백업 시 DB와 실제 파일을 함께 보존하세요. 기록은 절대 경로를 저장하므로 파일을 이동하면 기록에서 열리지 않을 수 있습니다.

## 기존 기능
브랜드 CRUD, 기본/상세 콘텐츠 기획, Ollama 옵션, 보관함, 마케팅 전략, 7/30일 콘텐츠 일정, CSV/TXT 내보내기, 로고 및 PNG/JPG 이미지 합성, 시스템 로그 유지. Ollama는 별도 설치 후 `ollama pull qwen2.5:3b` 및 로컬 AI 선택. 이번 버전은 MP4 및 SNS 자동 게시를 지원하지 않습니다.

## 비용 및 권리
Pillow, imageio-ffmpeg, edge-tts 사용. Edge 연동은 테스트 시 별도 API 키/요금 설정을 요구하지 않지만 무료 지속성, 서비스 이용 허가 및 상업용 권리는 보장하지 않습니다. 공식 Azure 무료 등급 역시 상업용 음성 출력 권한을 별도 확인해야 합니다. 공개 게시용 음성은 적법한 라이선스를 확보하세요. 외부 서비스로 보내기 전 개인/고객정보를 제거하세요.

## 테스트
`python -m unittest discover -v` (GUI 가능한 환경). TEST_RESULTS.txt: 기존 33개 + 신규 10개, Linux 가상 디스플레이에서 43개 통과. 신규 음성 합성 테스트는 실제 FFmpeg 변환과 모의 합성(테스트 톤)을 사용하며 실제 한국어 온라인 합성 및 Windows 스피커 재생은 검증하지 않았습니다. 사용자 환경에서 확인 필요.

## V1.5 숏폼 영상
1. 콘텐츠 기획에서 초안을 생성하거나 기획 보관함에서 저장 기획을 선택합니다.
2. 음성·자막 탭에서 음성을 제작합니다. 공개용은 권리 확보 음성을 사용하세요.
3. 숏폼 영상 탭에서 기획 가져오기, 음성·자막 가져오기를 누릅니다. 최근 브랜드 이미지 또는 기본 장면 제작으로 장면을 추가하거나 직접 이미지 파일을 선택합니다. 자동 가져온 파일의 주제와 내용이 일치하는지 확인하세요.
4. 이미지 순서를 조절하고 선택적으로 사용 권한을 확보한 배경음악을 선택합니다. 음량 15% 기본, 컷 또는 검은 화면을 거치는 페이드 전환을 선택합니다.
5. MP4 영상 제작을 누릅니다. 1080×1920, 30fps, H.264/AAC. 내레이션 실제 길이 기준(0.5~180초), 이미지 1~30개. 자막은 화면에 직접 합성됩니다. 장면과 자막 개수가 일치하고 시간 조건이 맞으면 자막 시작 시간을 기준으로 장면 배치, 아니면 균등 배분.
6. 영상 미리보기는 OS 기본 동영상 플레이어를 열며, MP4 저장은 원하는 위치에 복사합니다. 자동 제작 원본은 data/videos에, 기본 장면은 data/video_assets에 저장됩니다. 기존 DB에 기록된 절대 파일 경로를 유지하세요.
7. 기존 파일과 신규 파일을 따로 백업하세요. DB 복사만으로 이미지/음성/영상 파일은 복사되지 않습니다. SNS 게시 기능은 포함되지 않습니다.

영상 렌더링은 로컬 FFmpeg/Pillow 기반으로 추가 API 비용이 없습니다. 기존 Edge 음성의 이용권한 제한은 그대로 적용됩니다. Windows 재생은 현지 테스트 필요. 페이드는 교차 디졸브가 아닌 검은 화면 전환입니다.

## V1.6 SNS 게시물
1. SNS 게시물 탭에서 브랜드 및 채널 선택. 현재 초안 또는 보관함 기획을 가져오거나 주제를 직접 입력합니다.
2. 게시물 자동 생성 후 제목, 본문, 설명, 키워드, 해시태그를 수정합니다. 채널을 변경하면 다시 생성하세요. 다른 주제라면 기존 기획 문구가 맞는지 확인하거나 브랜드를 다시 선택해 초기화하세요.
3. 원본 URL 및 캠페인을 입력하고 UTM 생성. 방문 사이트에 분석 도구가 있어야 실제 유입 측정이 가능합니다. SNS에 따라 링크는 클릭되지 않을 수 있습니다.
4. 썸네일 및 MP4는 선택 버튼 또는 브랜드 제작 기록에서 선택합니다. 기존 파일은 삭제하지 마세요.
5. 미리보기 갱신, 전체 복사/본문 복사, 기록 저장, TXT 저장, ZIP 내보내기 사용. ZIP에는 post.txt, post.json, CHECKLIST.txt 및 선택된 실제 소재가 들어갑니다.
6. 실제 발행은 수동입니다. 규칙 기반 문구 최적화이며 실시간 검색량 분석, 검색 순위 보장, 플랫폼 API 연동은 지원하지 않습니다. 권리 및 사실 검수 후 사용하세요.

## V1.6 검증
기존 52개 및 신규 10개 테스트 통과 (Linux 가상 디스플레이). Windows 실사용 및 실제 SNS 게시 결과는 검증하지 않았습니다.

## V1.7 YouTube 공식 API (개인 테스트용)

기존 기능을 유지하고 YouTube 탭을 추가했습니다. Google Cloud Console에서 YouTube Data API v3를 활성화하고 Google Auth Platform에서 Desktop app OAuth 클라이언트를 생성합니다. 외부 앱 테스트 모드라면 본인 계정을 테스트 사용자로 추가합니다. 기존 OAuth JSON도 같은 프로젝트에 API가 활성화되고 필요한 권한을 승인할 수 있다면 재사용 가능합니다. OAuth JSON 및 토큰을 타인에게 보내지 마세요.

1. 기존 프로그램 종료, ZIP을 Downloads에 압축 해제, V1.7 폴더 이동.
2. `python -m pip install -r requirements.txt`
3. `python migrate_db.py "기존 V1.6 DB 실제 경로"` (최초 실행 전, 원본 보존)
4. `python app.py`
5. SNS 게시물 탭에서 YouTube Shorts 게시물 및 MP4를 준비합니다.
6. YouTube 탭에서 브랜드 선택 → Google OAuth 로그인 → Desktop OAuth JSON 선택 → 브라우저에서 승인 → 실제 채널 확인.
7. 현재 SNS 게시물 가져오기, 영상 확인, 제목/설명/태그 수정, 공개 범위 private 선택, 아동용 및 공개 대상 합성 콘텐츠 여부 선택, 소재 사용권 확인.
8. 최종 승인 후 업로드. 결과는 접수 상태로 기록되며 처리 완료 여부는 Studio 또는 통계 수집으로 확인합니다. 실패/응답 누락 시 Studio를 먼저 확인하고 중복 업로드하지 마세요.
9. 업로드 기록 선택 → 통계 수집 또는 영상 열기. 조회수 및 좋아요는 API가 제공한 값입니다.

토큰은 메모리에만 보관하며 재시작 때 재인증합니다. 연결 해제는 로컬 계정/업로드 기록을 삭제하고 Google 권한 관리 페이지를 엽니다. 기존 영상 자체는 삭제하지 않습니다. 통계는 29일 초과 시 UI 갱신 과정에서 삭제합니다. 외부 고객용 정식 출시 전 개인정보 처리방침, OAuth 검증, 데이터 보존/삭제 및 권한 철회 절차, API 정책 준수 검토가 필요합니다. 공개 여부는 Google 프로젝트 및 채널 상태에 따라 제한될 수 있습니다. Edge TTS 테스트 음성은 상업적 사용권 확인 전 공개하지 마세요. 실제 도박 홍보/불법 베팅 유도 및 스팸 콘텐츠는 게시하지 마세요.

공식 문서: https://developers.google.com/youtube/data/guides/uploading_a_video ; https://developers.google.com/youtube/terms/developer-policies ; https://www.youtube.com/t/terms ; https://policies.google.com/privacy

테스트: 기존 62개 + 신규 7개. API 응답은 모의 테스트이며 실제 OAuth 및 네트워크 업로드, Windows 환경은 별도 검증 필요.
