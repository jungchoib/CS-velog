# [자동화] 외부 포트 0개로 만드는 맥미니 24시간 Slack AI 봇 (Socket Mode + Gemini Function Calling)

- Link: https://velog.io/@jungchoi1/%EC%9E%90%EB%8F%99%ED%99%94-%EC%99%B8%EB%B6%80-%ED%8F%AC%ED%8A%B8-0%EA%B0%9C%EB%A1%9C-%EB%A7%8C%EB%93%9C%EB%8A%94-%EB%A7%A5%EB%AF%B8%EB%8B%88-24%EC%8B%9C%EA%B0%84-Slack-AI-%EB%B4%87-Socket-Mode-Gemini-Function-Calling
- Published: Thu, 03 Dec 2026 15:34:44 GMT

<h2 id="개요">개요</h2>
<p>맥미니 홈서버에서 24시간 돌아가는 개인 취준 루프 AI 비서(<code>slack-job-bot</code>)를 구축했다.
핵심 설계 목표는 3가지였다.</p>
<ol>
<li>집 공유기·맥미니에 <strong>외부 인바운드 포트를 단 1개도 열지 않고</strong> 슬랙과 통신할 것</li>
<li>개인정보가 포함된 원본 폴더(<code>raw/</code>)는 완전히 격리하고, 봇은 정제된 <code>wiki/</code> 사본만 읽게 할 것</li>
<li>무료 API(<code>gemini-3.5-flash-lite</code>)로 시작하되, 추후 다른 LLM으로 쉽게 교체할 수 있는 어댑터 구조를 갖출 것</li>
</ol>
<hr />
<h2 id="아키텍처-핵심-개념-정리">아키텍처 핵심 개념 정리</h2>
<h3 id="1-왜-webhook-대신-socket-mode를-썼는가">1. 왜 Webhook 대신 Socket Mode를 썼는가?</h3>
<ul>
<li><strong>Webhook (Stateless HTTP)</strong>: 슬랙 서버가 내 서버의 공인 도메인(<code>https://...</code>)으로 직접 POST 요청을 쏘는 방식. 수만 개 회사가 쓰는 상용 앱에서는 연결 유지 비용과 로드밸런싱 때문에 Webhook이 필수(<code>Signing Secret</code> 검증 포함)지만, 집 홈서버에서는 외부 포트를 열어야 하는 부담이 있다.</li>
<li><strong>Socket Mode (Stateful WebSocket)</strong>: 내 맥미니가 먼저 슬랙 서버로 아웃바운드 WebSocket 연결을 걸어 유지하는 방식. 외부 포트를 하나도 열지 않고 안전하게 개인 봇을 운영할 수 있다.</li>
</ul>
<h3 id="2-xapp--토큰-vs-xoxb--토큰의-역할">2. <code>xapp-</code> 토큰 vs <code>xoxb-</code> 토큰의 역할</h3>
<ul>
<li><strong><code>xapp-...</code> (App-Level Token)</strong>: 맥미니 ↔ 슬랙 간 Socket Mode 통로를 여는 전용 출입증(<code>connections:write</code>).</li>
<li><strong><code>xoxb-...</code> (Bot User OAuth Token)</strong>: 워크스페이스 주인이 봇에게 위임한 권한(<code>chat:write</code>, <code>channels:read</code>, <code>channels:history</code>, <code>app_mentions:read</code>)으로 실제 메시지를 읽고 쓰는 열쇠.</li>
</ul>
<hr />
<h2 id="보안-격리--하이브리드-역할-분담">보안 격리 &amp; 하이브리드 역할 분담</h2>
<h3 id="1-민감-정보-격리-raw-제외--경로-탈출-방어">1. 민감 정보 격리 (<code>raw/</code> 제외 + 경로 탈출 방어)</h3>
<p><code>rsync</code>를 사용해 봇 전용 디렉토리(<code>~/slack-bot-data/wiki/</code>)에만 마크다운 문서를 동기화하고, <code>wiki_tools.py</code>에서 <code>os.path.realpath()</code>로 상위 디렉토리(<code>../</code>) 접근을 차단했다.</p>
<h3 id="2-구독-모델-vs-api-하이브리드-운영">2. 구독 모델 vs API 하이브리드 운영</h3>
<p>웹 구독 플랜(ChatGPT Plus, Gemini 등)의 채팅 세션을 비공식 우회로 24시간 봇에 물리는 것은 불안정하다. 대신 역할을 명확히 나눴다.</p>
<ul>
<li><strong>슬랙 봇 (24시간 API)</strong>: <code>#데일리-할일</code>(오전 9시 브리핑), <code>#인성면접-연습</code>(오후 8시 위키 기반 질문 출제), <code>#지원-트래킹</code>(SQLite DB 기록/조회) 및 <strong>&quot;오늘 해야 할 딥 작업 + 복붙용 프롬프트 추천&quot;</strong> 담당</li>
<li><strong>딥한 작업 (IDE / 구독 상위 모델)</strong>: 기업 심층분석, 도메인·연봉 기준 수립, 자소서 초안 작성은 상위 모델로 진행한 뒤 <code>wiki/</code>에만 반영</li>
</ul>
<h3 id="3-llm-어댑터-패턴-llm_clientpy">3. LLM 어댑터 패턴 (<code>llm_client.py</code>)</h3>
<p><code>GeminiProvider</code>와 <code>OpenAIProvider</code>를 동일한 <code>generate(system_prompt, user_message)</code> 인터페이스로 추상화해, <code>.env</code>의 <code>LLM_PROVIDER</code> 값만 바꾸면 모델과 공급자를 즉시 교체할 수 있게 구성했다.</p>
<hr />
<h2 id="트러블슈팅-기록">트러블슈팅 기록</h2>
<ol>
<li><strong><code>conversations.list</code>의 <code>missing_scope: groups:read</code> 에러</strong><ul>
<li>공개 채널 권한(<code>channels:read</code>)만 부여한 상태에서 코드가 <code>types=&quot;public_channel,private_channel&quot;</code>을 호출해 채널 ID 매핑이 비어 버렸다. <code>types=&quot;public_channel&quot;</code>로 수정해 해결했다.</li>
</ul>
</li>
<li><strong>모델 404 에러 (<code>gemini-2.5-flash</code> → <code>gemini-3.5-flash-lite</code>)</strong><ul>
<li>신규 사용자에게 구버전 모델이 비활성화되어 404가 발생했다. <code>gemini-3.5-flash-lite</code>로 교체해 정상 응답을 확인했다.</li>
</ul>
</li>
<li><strong>도구 호출(AFC) 후 <code>&quot;조회 중...&quot;</code> 문구만 출력하고 멈추는 현상</strong><ul>
<li><code>Models.generate_content</code> 대신 권장 방식인 <code>Chat.send_message</code>로 전환하고, 시스템 프롬프트에 *&quot;진행 중 문구 없이 도구 실행 결과를 확인한 뒤 최종 결과만 출력하라&quot;* 는 규칙을 명시해 해결했다.</li>
</ul>
</li>
</ol>
<hr />
<h2 id="24시간-무중단-운영을-위한-향후-과제-launchd-sh-등록">24시간 무중단 운영을 위한 향후 과제 (<code>launchd</code> <code>.sh</code> 등록)</h2>
<p>터미널에서 <code>python bot.py</code>로 직접 실행하면 터미널/SSH 세션 종료, 맥미니 재부팅, 일시적 네트워크 에러 시 봇이 함께 종료된다.
따라서 macOS 기본 서비스 관리자인 <code>launchd</code>에 <code>RunAtLoad</code>와 <code>KeepAlive</code> 옵션을 넣은 <code>.sh</code> 스크립트(<code>LaunchAgents</code> plist 생성 및 로드)를 추가해 두면, 재부팅 후 자동 시작과 크래시 시 자동 복구까지 완벽한 24시간 상시 운영이 가능하다.</p>
