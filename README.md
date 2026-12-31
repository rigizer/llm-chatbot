# 도란도란 💌

**사진 동아리에서 만난 서연과 둘만의 추억을 떠올리며 대화하는 연애 시뮬레이션**

SKT FLY AI Challenger 8기 1팀의 LLM 챗봇 프로젝트입니다. 서연에게 처음 만난 날을 물어보거나, 선물했던 키링을 아직 가지고 있는지 물어보세요. 질문과 가까운 기억을 찾아 서연의 답장에 반영합니다.

![서연과 첫 만남과 키링에 대해 대화하는 화면](docs/chat.png)

[화면 둘러보기](#화면-둘러보기) · [빠른 시작](#빠른-시작) · [기억 추가하기](#기억-추가하기) · [개발 및 테스트](#개발-및-테스트)

## 화면 둘러보기

### 1. 누구와 대화할까요?

**사진 동아리 서연**을 선택하면 두 사람이 함께 보낸 날들의 이야기가 따라옵니다. 내 이름과 성격은 자유롭게 바꿀 수 있어요. **직접 설정**에서는 상대의 이름과 성격, 관계도 새로 쓸 수 있습니다. 이때 서연의 추억은 검색에서 제외됩니다.

![서연의 프로필과 관계 설정](docs/setup.png)

### 2. 어떤 기억을 떠올렸을까요?

답장 아래 **우리의 기억**을 펼치면 이번 대화에서 검색된 장면을 읽을 수 있습니다. 예를 들어 “내가 준 키링 아직 가지고 있어?”라고 물으면 키링이 어디에 걸려 있는지 담은 이야기를 찾습니다.

![답장 아래에서 함께한 기억을 펼친 모습](docs/sources.png)

### 3. 휴대폰에서도 이어지는 대화

<img src="docs/mobile.png" width="320" alt="모바일에서 본 서연과의 대화">

네 화면은 로컬 데모에서 직접 캡처했습니다. 데모는 검색된 장면에 작성해 둔 예시 답장을 보여 줍니다. 자유롭게 답장을 생성하려면 OpenAI API 키를 설정하세요.

## 빠른 시작

Docker Compose v2를 준비하고 저장소 루트에서 실행합니다.

```bash
cp .env.example .env
docker compose up --build -d
docker compose ps
```

[대화 시작](http://localhost:8000) · [상태 확인](http://localhost:8000/health) · [API 문서](http://localhost:8000/docs)

| .env 설정 | 기본값 | 용도 |
| --- | --- | --- |
| OPENAI_API_KEY | 비어 있음 | 빈 값은 오프라인 데모, 키를 넣으면 OpenAI 생성 모드 |
| OPENAI_MODEL | gpt-4.1-mini | OpenAI 모델 이름 |
| RAG_TOP_K | 3 | 답장에 참고할 기억 수의 상한, 1~10 |
| PORT | 8000 | Docker 호스트 포트 |

설정을 바꾸고 `docker compose up -d --force-recreate`로 다시 띄웁니다. 종료할 때는 `docker compose down`을 사용합니다. ChromaDB 색인은 이름이 있는 볼륨에 남습니다.

> OpenAI 모드에서는 설정, 최근 대화, 검색된 기억과 질문이 OpenAI로 전송되고 사용료가 발생할 수 있습니다. 실제 개인정보와 API 키를 자료에 넣지 마세요. 인증이 없는 로컬 개발용 서비스입니다.

## 답장이 만들어지는 과정

```mermaid
flowchart LR
    D["data/ 서연의 이야기"] --> S["LangChain 문서 분할"]
    S --> C[("ChromaDB")]
    U["질문 + 설정 + 최근 대화"] --> A["FastAPI /chat"]
    A --> R
    subgraph LangGraph
      R["retrieve · 기억 검색"] --> G["respond · 답장 작성"]
    end
    C -->|서연 선택 시| R
    G --> L["LangChain + OpenAI 또는 데모 예시"]
    L --> B["답장 + 우리의 기억"]
```

- **시작할 때** UTF-8 문서를 600자 단위로 나누고 최대 80자를 겹칩니다. 내용과 메타데이터가 달라진 조각을 갱신하고 사라진 조각은 삭제합니다.
- **질문할 때** 한국어 2~3글자 조합을 로컬 벡터로 변환하고 ChromaDB 후보를 본문과 제목의 일치도로 다시 정렬합니다. 같은 뜻이라도 표현이 크게 다르면 놓칠 수 있습니다.
- **대화할 때** 브라우저는 최근 메시지 12개를 보냅니다. 설정과 사용자 발화에서 질문과 겹치는 내용도 찾아 참고합니다. 대화는 공유 색인에 쓰지 않습니다. 새로고침하면 대화가 초기화되고 프로필은 탭의 sessionStorage에 남습니다.

## 기억 추가하기

기본 기억 14개와 [미리 계산한 벡터](backend/relationship_ngrams_v2.json)를 함께 제공합니다. 빈 DB에서도 첫 실행 시 문서 ID가 일치하는 벡터를 한 번에 등록합니다. 별도 수집이나 임베딩 API 호출은 필요 없습니다. 변경·추가된 문서만 로컬에서 계산합니다. 기본 자료를 변경해 배포할 때는 저장소 루트에서 `python -m backend.index`를 실행하고 갱신된 JSON도 함께 커밋하세요.

기본 자료는 서연의 취향과 두 사람의 사건을 직접 창작한 가상 설정입니다. [data/](data/)에 사건별로 Markdown이나 TXT 파일을 추가하세요. 한 장면에 대화에서 쓸 법한 표현을 함께 담으면 검색에 도움이 됩니다.

```md
# 처음 같이 찍은 네 컷 사진

축제 마지막 날 둘이 네 컷 사진을 찍었다. 마지막 컷에서 같은 표정을 지어서 한참 웃었다.

대화 예시: 그 사진 아직 내 지갑에 있어. 마지막에 우리 둘 다 눈 감은 거 볼 때마다 웃겨.
```

`docker compose restart chatbot`으로 다시 색인한 뒤 “우리 네 컷 사진 기억나?”라고 물어보세요. 모든 서연 사용자에게 공통으로 보여도 되는 자료만 넣으세요.

## 개발 및 테스트

Python 3.12 기준으로 저장소 루트에서 실행합니다.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # 파일이 없을 때만
python -m unittest discover -s tests -v
uvicorn backend.main:app --port 8000
```

Windows PowerShell에서는 `.venv\Scripts\Activate.ps1`로 활성화합니다. 로컬 색인은 기본적으로 `.chroma/`에 저장됩니다. 동일한 색인에는 서버 프로세스 하나만 연결하세요.

- `GET /health`에서 동작 모드와 색인 조각 수를 확인합니다.
- `POST /chat`은 설정(config), 대화 기록(history), 질문(user_input)을 받고 reply, sources, mode를 반환합니다. 기본 캐릭터를 사용하려면 config.lore를 true로 지정합니다.
- [테스트](tests/)는 임시 색인으로 문서 동기화, 캐릭터 분리, 검색과 프롬프트 전달을 검증합니다. OpenAI 호출은 대체 모델로 테스트합니다.

## 개발
- 한재용 [[rigizer](https://github.com/rigizer)]
- 서채영 [[szzairong](https://github.com/szzairong)]
- 윤수용 [[Richardyun01](https://github.com/Richardyun01)]
- 윤아영 [[azeroo0](https://github.com/azeroo0)]
- 윤혜린 [[YOOhyerin](https://github.com/YOOhyerin)]

## GitHub Actions와 서버 배포

PR과 main에서 테스트 및 빈 볼륨으로 Compose 기동을 확인합니다. 최신 main만 SSH로 배포합니다. Actions에서 수동으로 다시 실행할 수도 있습니다.

- 저장소 Actions secrets에 SSH_HOST, SSH_PORT, SSH_USER, SSH_PASSWORD를 등록합니다. OPENAI_API_KEY는 선택 사항이며 비어 있으면 서버의 기존 설정을 유지합니다.
- SSH_KNOWN_HOSTS에는 신뢰할 수 있는 경로로 확인한 OpenSSH known_hosts 항목을 권장합니다. 생략하면 최초 접속 시 호스트 키를 신뢰하고 Actions 캐시에 보관합니다. 캐시 만료 시 다시 최초 접속으로 처리합니다.
- Linux 서버에 Docker Compose v2, tar, bash, flock과 Docker 실행 권한이 필요합니다. 서버 작업 경로는 ~/Desktop/docker/llm-chatbot 입니다. active가 현재 버전을 가리키며 .env는 서버에만 보관합니다. 이전 cron 배포를 설치했다면 해당 update.sh 예약을 먼저 해제하세요.
- 배포 후 /health의 색인 수를 확인합니다. 실패하면 직전 정상 릴리스가 있을 때 재기동을 시도합니다. 이전 릴리스 폴더는 서버에 남습니다.
- 같은 Docker 호스트의 Nginx Proxy Manager를 llm-chatbot-proxy 외부 네트워크에 연결하고 HTTP 대상 llm-chatbot, 포트 8000으로 지정합니다. 운영 컨테이너는 호스트 포트를 공개하지 않습니다. Docker Compose v2.24 이상을 권장합니다. 공개 전 인증과 요청 제한을 설정하세요.

## Python 3.16 호스트

3.16 알파에서는 기본 기억의 벡터 생성과 API 클라이언트가 표준 라이브러리만으로 동작합니다. 위의 Docker Compose를 먼저 실행한 후 다음 명령을 사용하세요.

```bash
python3.16 chat_client.py '우리 처음 만난 날 기억나?'
python3.16 -m backend.index
```

서버 컨테이너는 Python 3.12를 사용합니다. 현재 ChromaDB에 필요한 onnxruntime의 CPython 3.16 패키지가 없어 서버 전체를 3.16에 직접 설치할 수 없습니다. 본문이 600자를 넘는 문서의 색인 생성에는 LangChain 분할기가 필요하므로 3.12 개발 환경을 사용하세요.
