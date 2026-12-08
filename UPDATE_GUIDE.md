# 자막 처리 개선판 적용 안내

기존 저장소의 다음 파일만 교체/추가하세요. ZIP 전체를 기존 저장소에 덮어쓰지 마세요.
- prep.py
- translate_videos.py
- translation_budget.py (신규)
- .github/workflows/translate_video.yml
- test_caption_fallback.py
- test_translation_budget.py (신규)
- .gitignore (기존 설정과 병합 가능)
- .github/workflows/add_video.yml

GitHub main 브랜치에 파일을 커밋하면 기존 add.bat 및 아이패드 추가 기능을 그대로 사용할 수 있습니다. queue.txt, videos, index.html은 변경하지 않았습니다. 기존 영상의 오류는 자동으로 수정하지 않습니다.

## 테스트 (API 0회)
```
python test_caption_fallback.py
python test_translation_budget.py
```
## 오류 영상 1개를 먼저 미리보기 (Windows CMD)
기존 Git clone 폴더에서 실행하세요. .env 또는 환경 변수에 기존 Supadata 키가 있으면 외부 API 경로를 쓸 수 있습니다. 키를 커밋하지 마세요.
```
git pull --ff-only origin main
python prep.py --preview "https://www.youtube.com/watch?v=BXbq2Zp6Cjs"
```
미리보기는 `.caption-cache/BXbq2Zp6Cjs-preview.json`에 저장되며 기존 영상과 번역을 변경하지 않습니다. yt-dlp가 기본이며, Supadata 경로를 명시하려면 CMD에서 `set SHADOW_CAPTION_PROVIDER=supadata`를 먼저 실행하세요. 캐시가 없으면 Supadata 호출은 발생할 수 있습니다. 이 모드에서는 Google 번역을 호출하지 않습니다. 실제 음성 및 원문과 비교하세요.

미리보기를 확인한 후에만 같은 환경에서 `python prep.py --force "https://www.youtube.com/watch?v=BXbq2Zp6Cjs"`로 다시 생성할 수 있습니다. 재생성은 기존 문장별 학습 진도와 인덱스를 불일치시킬 수 있으므로 원본 파일 및 브라우저 학습 데이터를 먼저 백업하세요. 두 번째 오류 영상 ID는 4RFe5g2ruXI입니다. `python publish_safe.py`는 실제 원격에 변경을 게시하므로 확인 후에만 실행하세요. 게시 시 기존 번역 워크플로가 실행될 수 있습니다.

## 비용
번역은 실행당 최대 150,000자, 월간 450,000자(UTC 기준)이며 350,000자부터 경고합니다. `--dry-run`은 API를 호출하거나 사용량을 차감하지 않습니다(공유 원장 조회는 필요). GitHub의 translation-budget 브랜치를 자동 생성하고 API 요청 전에 전체 영상의 예상 글자 수를 예약합니다. 두 워크플로 및 동일 origin을 이용하는 로컬 실행이 공유합니다. 원장에 쓰지 못하면 번역하지 않습니다. 실패한 번역도 예약량은 반환하지 않아 보수적으로 계산됩니다. 한도 초과 영상은 원문을 유지하고 다음 달 GitHub Actions의 자막 번역 워크플로를 수동 실행해 재개할 수 있습니다. 원장 브랜치를 삭제하거나 수정하지 마세요. 최초 적용 전 사용량 및 다른 앱/저장소 사용량은 반영되지 않으며 Google Cloud 청구 주기와 UTC 월 경계가 다를 수 있습니다. 실제 무료 한도 보장은 아니므로 Google Cloud 할당량 및 Supadata 계정 한도도 확인하세요. GitHub 원장에는 월별 예약 글자 수만 저장됩니다. Supadata 원본은 로컬 캐시 및 GitHub Actions 캐시에 저장되며 캐시 만료/삭제 시 재호출됩니다. 캐시는 비밀 저장소가 아니므로 민감한 영상에는 사용하지 마세요. 정확히 같은 문장의 중복 번역은 한 번만 요청하며 이미 완료한 언어는 건너뜁니다. 실패한 번역의 자동 재시도는 제거했습니다. 원문이 달라진 기존 영상은 재번역이 필요합니다.

## 검증 범위
가상 중첩 자막/중복 자막, 긴 문장과 짧은 문장, JSON 호환성, 번역 예산 및 두 로컬 저장소가 공유하는 Git 원장을 오프라인에서 검증했습니다. 실제 API 응답 및 실제 영상 재생 동기화, 로컬 문장부호 AI 모델, GitHub Actions 실행은 검증하지 못했습니다. JSON3 수집 로직은 기존 그대로이며 공통 문장 분리만 개선했습니다. Supadata에서 반복되는 일부 겹침 텍스트는 실제 반복 발화 삭제 위험 때문에 자동 제거하지 않습니다. 시간은 여전히 추정값입니다.
