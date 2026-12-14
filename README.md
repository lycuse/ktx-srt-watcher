# KTX 취소표 Discord 알림 봇 (GitHub-only)

GitHub Actions가 10분 간격으로 코레일을 조회하고, 잔여석이 발견되면 Discord로 알립니다.
조회는 코레일의 데이터센터/VPN 차단을 피하기 위해 **집 PC의 self-hosted runner**에서 실행합니다.

- Discord 알림만 전송합니다.
- 자동예약·대기예약·결제는 실행하지 않습니다.
- Cloudflare Worker, Cloudflare KV, Cloudflare Pages는 사용하지 않습니다.
- 감시 대상은 GitHub Actions Secret `WATCH_CONFIG_JSON`에, 중복 알림 이력은 집 러너의 로컬 파일에 저장합니다.

## 1. 필요한 준비

- GitHub 저장소
- Python 3.11 이상이 설치된 집 PC 또는 상시 켜둘 기기
- 코레일 계정
- Discord 서버의 Incoming Webhook

## 2. GitHub Secrets 등록

저장소의 **Settings → Secrets and variables → Actions → New repository secret**에서 아래 항목을 등록합니다.

| Name | Value |
|---|---|
| `KORAIL_ID` | 코레일 로그인 ID |
| `KORAIL_PW` | 코레일 비밀번호 |
| `DISCORD_WEBHOOK_URL` | Discord Incoming Webhook URL |
| `WATCH_CONFIG_JSON` | 아래 감시 설정 JSON 전체 |

`WATCH_CONFIG_JSON` 예시(수서↔대전 감시):

```json
{
  "settings": {
    "poll_interval_mode": "fixed",
    "poll_interval_min": 10,
    "urgent_poll_enabled": false
  },
  "watches": [
    {
      "id": "suseo-daejeon-20261219",
      "provider": "korail",
      "from": "수서",
      "to": "대전",
      "date": "2026-12-19",
      "time_min": "11:00",
      "time_max": "12:00",
      "train_types": ["KTX", "KTX-산천"],
      "passengers": {"adult": 1, "child": 0, "senior": 0},
      "seat_class": "general",
      "auto_reserve": false,
      "active": true
    },
    {
      "id": "daejeon-suseo-20261220",
      "provider": "korail",
      "from": "대전",
      "to": "수서",
      "date": "2026-12-20",
      "time_min": "13:00",
      "time_max": "15:00",
      "train_types": ["KTX", "KTX-산천"],
      "passengers": {"adult": 1, "child": 0, "senior": 0},
      "seat_class": "general",
      "auto_reserve": false,
      "active": true
    }
  ]
}
```

열차 종류는 코레일 통합 조회 기준입니다. 감시할 날짜·역·시간을 바꾸려면 JSON을 수정해 `WATCH_CONFIG_JSON` Secret을 갱신하면 됩니다. JSON은 공개 저장소 파일에 올리지 마세요.

## 3. 집 PC 러너 연결

저장소의 **Settings → Actions → Runners → New self-hosted runner**에서 운영체제를 선택하고 화면에 나오는 설치 명령을 집 PC에서 실행합니다.

러너 설정 중 additional labels에 반드시 `korail-home`을 입력합니다. 워크플로는 `[self-hosted, korail-home]` 라벨이 있는 기기에서만 실행됩니다.

Python 3.11 이상이 필요합니다. Windows PC라면 WSL2 Ubuntu를 사용하는 방법을 권장합니다. 자세한 설치와 상시 실행 설정은 [집 러너 안내](docs/SELF_HOSTED_RUNNER.md)를 참고하세요.

## 4. 실행 및 테스트

1. 러너가 GitHub의 Runners 화면에서 초록색 **Idle** 상태인지 확인합니다.
2. 저장소의 **Actions → ticket-watch → Run workflow**에서 `test_notify: discord`를 선택해 Discord 테스트 메시지를 보냅니다. 이 테스트는 열차를 조회하거나 예약하지 않습니다.
3. 정상 확인 후 자동 스케줄이 약 10분마다 실행됩니다. GitHub 스케줄러 특성상 실제 시작 시각은 몇 분 늦어질 수 있습니다.

## 주의

- 집 PC와 러너가 꺼져 있거나 인터넷이 끊기면 감시도 중단됩니다.
- 중복 알림 이력은 러너의 `.ktx-srt-watcher-state.json` 파일에 보관됩니다. 러너를 다른 PC로 옮길 때 이 파일도 복사해야 이전 알림 이력이 이어집니다.
- Discord 웹훅 URL, 코레일 ID/비밀번호는 채팅이나 코드에 붙여넣지 말고 GitHub Secrets에만 저장하세요.
- 이 봇은 좌석을 찾아 알려주는 용도입니다. 실제 좌석과 예매 가능 여부는 코레일톡에서 직접 확인하고 예매하세요.
