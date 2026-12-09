# Orca 채팅 세션의 원본 증발 한계와 역할 분리 — Antigravity·Codex 내장 원격 접근으로 전환하기

- Link: https://velog.io/@jungchoi1/Orca-%EC%B1%84%ED%8C%85-%EC%84%B8%EC%85%98%EC%9D%98-%EC%9B%90%EB%B3%B8-%EC%A6%9D%EB%B0%9C-%ED%95%9C%EA%B3%84%EC%99%80-%EC%97%AD%ED%95%A0-%EB%B6%84%EB%A6%AC-AntigravityCodex-%EB%82%B4%EC%9E%A5-%EC%9B%90%EA%B2%A9-%EC%A0%91%EA%B7%BC%EC%9C%BC%EB%A1%9C-%EC%A0%84%ED%99%98%ED%95%98%EA%B8%B0
- Published: Wed, 09 Dec 2026 06:30:46 GMT

<p>이전 글(<a href="https://velog.io/@jungchoi1/%EB%A7%A5%EB%AF%B8%EB%8B%88%EC%97%90-Orca-%EC%84%B8%ED%8C%85%ED%95%98%EA%B8%B0-%EC%84%B8%EC%85%98-%EC%A0%95%EB%A6%AC%EB%B6%80%ED%84%B0-Antigravity-%EC%9D%B8%EA%B3%84%EB%B3%B8%EC%9D%B4-%EC%82%AC%EB%9D%BC%EC%A7%84-%EC%9D%B4%EC%9C%A0%EA%B9%8C%EC%A7%80">맥미니에 Orca 세팅하기 — 세션 정리부터 Antigravity 인계본이 사라진 이유까지</a>)에서는 맥북과 맥미니에 흩어져 있던 Codex·Claude·Antigravity 대화를 맥미니 한곳으로 모으고, 밖에서도 Tailscale을 통해 맥미니의 Orca 환경에 붙어 작업을 이어가는 구성을 잡았다.</p>
<p>그런데 실제로 Orca 안에서 기존 채팅 세션을 다시 열어 대화를 이어가 보니, 세션 목록에 대화가 <strong>보이는 것</strong>과 에이전트의 <strong>원본 세션 상태가 그대로 복원되는 것</strong>은 전혀 다른 문제였다. Orca를 통해 Antigravity나 Codex 등의 채팅 세션을 다루다 보면 원본 세션 상태가 그대로 이어지지 않고 증발할 수 있다는 구조적 한계를 확인했다.</p>
<p>결국 도구의 역할을 다시 나누기로 했다. <strong>Orca는 일회성 오케스트레이션이 필요한 경우에만 사용</strong>하고, 맥락과 원본 상태를 잃어서는 안 되는 <strong>Antigravity와 Codex의 지속 세션은 각 애플리케이션의 네이티브 환경에서 유지하되 원격 접근도 각 앱의 내장 기능으로 대체할 수 있는지 직접 검증</strong>해 보았다.</p>
<hr />
<h2 id="orca에서-세션을-다시-열-때마다-뜨는-안내문">Orca에서 세션을 다시 열 때마다 뜨는 안내문</h2>
<p>Orca에서 이전에 진행하던 Antigravity 채팅을 다시 열어 대화를 이어가려 하면 매번 아래와 같은 시스템 안내가 먼저 붙었다.</p>
<pre><code class="language-text">Antigravity couldn't reopen its earlier session, so this chat continues in a new conversation that includes its earlier messages.</code></pre>
<p>원래 기대한 동작은 어제 쓰던 세션 DB를 그대로 다시 펼쳐 이어 쓰는 것이었다. 처음에는 일시적인 오류이거나 이전 버전에서 만들었던 대화방만 그런 줄 알았지만, 그사이 Orca와 Antigravity CLI(<code>agy 1.5.25</code>)를 여러 차례 업데이트한 뒤 새로 열어도 결과는 같았다.</p>
<p>겉으로는 이전 대화 내용이 화면에 보이니 이어지는 것처럼 느껴지지만, 실제로는 <strong>원본 세션을 열지 못해 매번 새 세션을 만들고 이전 대화 기록을 텍스트로 복사해 붙여 넣는 방식</strong>으로 동작하고 있었다.</p>
<hr />
<h2 id="로그와-실행-인자로-확인한-원본-상태-증발-원인">로그와 실행 인자로 확인한 원본 상태 증발 원인</h2>
<p>처음에는 &quot;로컬에 원본 세션이 저장되어 있는데, Orca가 이를 불러오기 위해 임시 공간에 만들어 둔 색인 파일이 시간이 지나 지워져서 다시 못 여는 것 아닌가?&quot;라고 추측했다. 하지만 실제로 떠 있는 프로세스 인자와 ACP(Agent Client Protocol) 서버 로그(<code>acp-server-*.log</code>), 그리고 Orca 트레이스 로그(<code>main.trace.ndjson</code>)를 열어 확인해 보니 <strong>원인과 순서가 정반대</strong>였다.</p>
<h3 id="1-세션마다-격리된---app-data-dir로-실행됨">1. 세션마다 격리된 <code>--app-data-dir</code>로 실행됨</h3>
<p>터미널에서 직접 실행하는 Antigravity는 기본적으로 <code>~/.gemini/antigravity-cli/conversations/</code> 아래에 대화 원본을 저장하고 <code>--resume</code>으로 이를 그대로 다시 연다. 반면 Orca는 <code>agy acp</code> 서버를 띄울 때 매번 해시로 분리된 별도 데이터 폴더를 넘기고 있었다.</p>
<pre><code class="language-text">agy acp --dangerously-skip-permissions \
  --app-data-dir ../Library/Application Support/orca/agy-sessions/&lt;세션별-해시&gt;</code></pre>
<p>이 디렉터리 내부를 확인해 보면 <code>mcp</code>, <code>skills</code>, <code>plugin_data</code> 등은 기존 사용자 설정 경로로 심볼릭 링크가 걸려 있지만, 정작 실제 대화 DB가 저장되는 <code>conversations/</code>는 세션 폴더마다 새로 분리되어 만들어진다.</p>
<p>이 구조 때문에 두 가지 단절이 생긴다.</p>
<ul>
<li>Orca 안에서 만든 대화는 기본 경로(<code>~/.gemini/antigravity-cli/conversations/</code>)에 남지 않아, 로컬 디스크에 파일이 남아 있더라도 터미널에서 그냥 <code>agy --resume</code>을 실행해서는 보이지 않는다(<code>--app-data-dir</code>로 해당 격리 경로를 직접 지정하지 않는 한 바로 이어갈 수 없다).</li>
<li>반대로 새 프로세스가 뜰 때도 이전 해시 폴더나 기본 경로의 원본 세션 DB를 그대로 열지 못한다.</li>
</ul>
<h3 id="2-sessionload-대신-sessionnew와-텍스트-인계본handoff-주입">2. <code>session/load</code> 대신 <code>session/new</code>와 텍스트 인계본(handoff) 주입</h3>
<p>임시 폴더(<code>/var/folders/.../orca-handoff-*.txt</code>)에 생기는 파일도 세션을 찾기 위한 색인이 아니었다. 시간이 지나 임시 파일이 지워져서 못 여는 것이 아니라, <strong>애초에 원본 세션을 열지 못하기 때문에 그 순간 임시 텍스트 파일을 뽑아서 넘겨주는 임시방편</strong>이었다.</p>
<p><code>agy acp</code> 자체는 기존 세션을 불러오는 기능을 지원하지만, 실제 ACP 서버 로그를 보면 Orca는 <code>initialize</code> 직후 기존 세션을 복원하는 <code>session/load</code> 요청을 보내지 않고 곧바로 <code>session/new</code>를 호출해 새 대화 ID를 생성했다.</p>
<pre><code class="language-text">ACP Request received: initialize
ACP Request received: session/new
ACP Request received: session/set_config_option
ACP Request received: session/prompt</code></pre>
<p>그리고 첫 <code>session/prompt</code> 요청을 보낼 때 Orca 자체 DB에 보관해 둔 이전 채팅 내역을 텍스트 스냅샷(<code>orca-handoff-*.txt</code>)으로 덤프해 프롬프트 앞단에 끼워 넣는다.</p>
<p>문제는 이 방식이 <strong>원본 상태 복원이 아니라 텍스트 요약 인계</strong>라는 점이다.</p>
<ul>
<li>에이전트의 내부 세션 상태와 캐시가 새 대화 기준으로 초기화된다.</li>
<li>대화가 길어지면 인계 텍스트 곳곳에 <code>[Orca: some saved chat messages or tool details omitted from this excerpt]</code>나 <code>[Orca: middle omitted]</code>가 들어가며 앞부분 맥락과 도구 실행 세부 결과가 잘려 나간다.</li>
</ul>
<h3 id="3-트랜스크립트-동기화-실패와-래퍼-의존-리스크">3. 트랜스크립트 동기화 실패와 래퍼 의존 리스크</h3>
<p>Orca의 <code>main.trace.ndjson</code> 로그에서도 <code>agentSession.antigravity-transcript-reconcile</code> 단계가 반복해서 실패(<code>reason: &quot;malformed&quot;</code>, <code>&quot;Antigravity chat did not catch up on turns made outside it&quot;</code>)하는 기록이 남아 있었다.</p>
<p>Antigravity처럼 재열기 자체가 텍스트 인계본으로 대체되는 경우뿐 아니라, Codex를 비롯한 다른 에이전트 채팅 세션 역시 Orca라는 중간 래퍼 계층에 원본 생명주기를 맡겨 두면 앱 재시작·세션 전환·인계 과정에서 원본 상태가 유실되거나 분기될 가능성을 완전히 배제하기 어렵다. 긴 호흡으로 프로젝트 맥락을 쌓아 가며 절대 잃어서는 안 되는 세션을 Orca 채팅창에만 의존하기에는 아직 위험 부담이 컸다.</p>
<hr />
<h2 id="도구별-세션-저장소-구조와-orca가-경로를-격리하는-이유">도구별 세션 저장소 구조와 Orca가 경로를 격리하는 이유</h2>
<p>이 과정을 파고들면서 한 가지 더 헷갈렸던 지점도 함께 정리됐다. <strong>&quot;데스크톱 앱에서 시작한 채팅과 터미널 CLI에서 시작한 채팅은 같은 경로를 공유하는가?&quot;</strong>, 그리고 <strong>&quot;왜 Orca는 굳이 기존 경로를 쓰지 않고 세션을 따로 격리해 두는가?&quot;</strong> 하는 문제였다.</p>
<h3 id="1-claude·codex와-다른-antigravity의-세션-저장-경로">1. Claude·Codex와 다른 Antigravity의 세션 저장 경로</h3>
<p>실제로 로컬 디렉터리와 <code>agy conversations list</code> 출력 결과를 대조해 보니, 에이전트마다 앱과 CLI의 세션 공유 방식 자체가 달랐다.</p>
<table>
<thead>
<tr>
<th>도구</th>
<th>앱 ↔ CLI 기본 세션 저장소</th>
<th>세션 공유 특징</th>
</tr>
</thead>
<tbody><tr>
<td><strong>Codex</strong></td>
<td><code>~/.codex/</code> 한곳 공유</td>
<td>데스크톱 앱(<code>app-server</code>)과 CLI가 같은 저장소를 써서 양쪽에서 대화가 그대로 보임</td>
</tr>
<tr>
<td><strong>Claude Code</strong></td>
<td><code>~/.claude/</code> 한곳 공유</td>
<td>CLI·확장·앱이 동일한 <code>projects/</code> 하위 기록을 공유해 서로 이어갈 수 있음</td>
</tr>
<tr>
<td><strong>Antigravity</strong></td>
<td><strong>앱(<code>~/.gemini/antigravity/</code>)</strong> / <strong>CLI(<code>~/.gemini/antigravity-cli/</code>)</strong> 분리</td>
<td>애초에 데스크톱 앱과 터미널 CLI의 기본 데이터 폴더(<code>app-data-dir</code>)가 나뉘어 있음</td>
</tr>
</tbody></table>
<p>Claude나 Codex와 달리 Antigravity는 터미널에서 <code>agy conversations list</code>나 <code>agy --resume</code>을 실행하면 <strong>CLI로 열었던 대화(<code>antigravity-cli/conversations/</code>)만</strong> 조회되고, 데스크톱 앱(<code>antigravity/conversations/</code>)에서 진행한 대화는 나오지 않는다. 여기에 Orca가 <code>~/Library/Application Support/orca/agy-sessions/&lt;해시&gt;/</code>라는 제3의 경로까지 따로 만들다 보니 앱·CLI·Orca 세 곳의 대화 목록이 완전히 갈라져 있었던 것이다.</p>
<p>다만 Orca와 네이티브 환경의 결정적인 차이는 명확하다. Antigravity 앱과 터미널 <code>agy</code>는 서로 폴더만 다를 뿐 <strong>각자 자기 폴더의 원본 세션 DB를 손실 없이 그대로 다시 열어(<code>resume</code>) 이어간다.</strong> 따라서 Antigravity로 장기 세션을 운영할 때는 앱과 CLI 중 주력 환경을 하나로 정해 그쪽에서 일관되게 이어 쓰면 된다.</p>
<h3 id="2-왜-orca는-에이전트-세션을-격리된-경로에-둘까">2. 왜 Orca는 에이전트 세션을 격리된 경로에 둘까?</h3>
<p>실제로 <code>~/Library/Application Support/orca/</code> 내부를 살펴보면 Antigravity용 <code>agy-sessions/</code>뿐만 아니라 Codex용 <code>codex-runtime-home/</code>, 그리고 Orca 자체 통합 DB인 <code>agent-session-domain.db</code>가 별도로 구성되어 있다. Orca가 이렇게 격리된 런타임 경로를 쓰는 이유는 멀티 에이전트 오케스트레이터로서의 설계 목적 때문이다.</p>
<ol>
<li><strong>병렬 실행 시 파일·DB 충돌 방지</strong>: Orca는 여러 탭이나 워커 에이전트를 동시에 띄워 병렬로 돌리는 도구다. 여러 프로세스가 기본 폴더(<code>~/.gemini/antigravity-cli/</code> 등) 하나를 동시에 건드리면 내부 SQLite DB(<code>conversation_summaries.db</code> 등)나 상태·락 파일에서 동시 쓰기 충돌이 날 수 있다. 그래서 <code>mcp</code>나 <code>skills</code>처럼 읽기 위주인 설정만 심볼릭 링크로 공유하고 세션 기록 폴더는 분리해 둔다.</li>
<li><strong>기존 사용자 환경 오염 방지</strong>: 오케스트레이션을 위해 Orca가 자체 훅(hook), 권한 옵션, 런타임 설정을 주입할 때 사용자의 기본 설정 폴더(<code>~/.codex/</code>, <code>~/.gemini/antigravity-cli/</code>)를 덮어쓰면 네이티브 터미널·앱 환경이 꼬일 수 있다. 이를 막기 위해 전용 런타임 홈을 따로 둔다.</li>
<li><strong>대화 상태의 중심을 Orca 자체 DB에 두는 구조</strong>: Orca는 여러 종류의 에이전트 대화를 한 화면에서 통합 검색하고 이종 에이전트 간 인계(handoff)까지 지원하기 위해 <code>agent-session-domain.db</code>를 중심으로 기록을 관리한다. 이 때문에 원본 세션 재접속이 까다로운 경우 원본 DB를 직접 복원하는 대신, 격리된 새 프로세스를 띄우고 Orca DB에 저장된 대화를 텍스트 스냅샷으로 밀어 넣는 방식을 택하게 된다.</li>
</ol>
<p>아이러니하게도 Orca가 세션을 격리해 둔 <strong>바로 그 설계 이유(병렬 실행·충돌 방지·일회성 워커 관리)</strong>가, 내가 내린 결론인 <strong>&quot;일회성 오케스트레이션만 Orca에 맡기고 장기 세션은 네이티브로 분리한다&quot;</strong>는 운영 방식과 구조적으로 정확히 맞아떨어졌다.</p>
<hr />
<h2 id="역할-분리--orca는-일회성-오케스트레이션에만-쓰기">역할 분리 — Orca는 일회성 오케스트레이션에만 쓰기</h2>
<p>원인과 설계 배경까지 파악하고 나니 기준이 한층 명확해졌다. Orca 자체를 걷어내는 대신, <strong>세션 원본이 증발해도 괜찮은 작업</strong>과 <strong>원본 상태를 끝까지 보존해야 하는 작업</strong>을 기준으로 도구의 역할을 분리했다.</p>
<table>
<thead>
<tr>
<th>구분</th>
<th>사용 도구</th>
<th>운용 기준</th>
</tr>
</thead>
<tbody><tr>
<td><strong>일회성 오케스트레이션</strong></td>
<td><strong>Orca</strong></td>
<td>워크트리 분리, 여러 에이전트 병렬 실행·교차 리뷰, 단발성 위임 작업처럼 결과물이 코드·문서 파일로 즉시 남고 세션 자체는 끝나면 버려도 되는 작업</td>
</tr>
<tr>
<td><strong>장기·핵심 세션 유지</strong></td>
<td><strong>Antigravity / Codex 네이티브 환경</strong></td>
<td>이전 대화 맥락, 도구 실행 이력, 원본 세션 DB(<code>--resume</code> 등)가 손실 없이 그대로 유지되어야 하는 작업. 앱/CLI 중 정한 본진 저장소를 그대로 유지</td>
</tr>
</tbody></table>
<p>작업 결과가 파일이나 커밋으로 바로 확정되는 단발성 태스크에서는 여러 에이전트를 격리해 한 화면에서 묶어 돌리는 Orca의 오케스트레이션 구조가 장점으로 작동한다. 반면 며칠에 걸쳐 맥락을 이어 가야 하는 본진 세션을 다룰 때는 중간 래퍼를 거치지 않고 각 애플리케이션이 직접 관리하는 네이티브 세션을 쓰는 편이 안전하다.</p>
<p>남은 과제는 기존에 Orca가 대신해 주던 <strong>'맥미니의 본진 세션에 외부 맥북에서 붙어 이어 쓰기'</strong>를 Antigravity와 Codex 각각의 내장 원격 접근 기능으로 대체할 수 있는지 확인하는 일이었다. 실제로 두 도구를 차례로 검증해 보니 결과가 뚜렷하게 갈렸다.</p>
<hr />
<h2 id="antigravity-내장-기능으로-원격-접근하기">Antigravity 내장 기능으로 원격 접근하기</h2>
<p>원했던 구성은 명확했다. 맥미니에서 돌아가는 Antigravity 데스크톱 앱의 원본 채팅 세션(<code>~/.gemini/antigravity/conversations/</code>)을 그대로 유지한 채, 외부 맥북에서도 <strong>네이티브 Antigravity 앱 형태 그대로</strong> Tailscale을 통해 붙어 이어 쓰는 것이다. 이를 위해 Antigravity가 공식 제공하는 두 가지 내장 원격 기능을 차례로 확인해 보았다.</p>
<h3 id="1-connect-over-ssh--macos-호스트-미지원">1. <code>Connect over SSH</code> — macOS 호스트 미지원</h3>
<p>Antigravity 데스크톱 앱(<code>v2.33.0+</code>)은 로컬 앱 창에서 원격 머신에 직접 연결하는 <strong>Connect over SSH</strong>(<code>Connect to SSH Host…</code>) 기능을 내장하고 있다. 로컬 앱 UI를 그대로 쓰면서 에이전트와 세션 데이터는 원격 호스트에서 직접 실행되는 구조라 원래 의도에 가장 부합하는 방식이었다.</p>
<p>하지만 공식 요구사항을 확인해 보니 <strong>원격 호스트 OS가 64-bit Linux(<code>glibc 2.26+</code>)로 제한</strong>되어 있었다. macOS와 Windows는 원격 호스트로 지원되지 않아(<code>UNSUPPORTED_HOST</code>), Tailscale SSH가 열려 있더라도 맥북의 Antigravity 앱에서 맥미니 호스트로 직접 붙는 구성은 사용할 수 없었다.</p>
<h3 id="2-remote-control--웹-전용-클라이언트와-네트워크-경로의-한계">2. <code>Remote Control</code> — 웹 전용 클라이언트와 네트워크 경로의 한계</h3>
<p>다음 대안은 맥미니의 Antigravity 앱 설정(<code>Settings</code> → <code>Application</code> → <code>Enable Remote Control</code>)을 켜서 실행 중인 세션을 외부에 노출하는 내장 <strong>Remote Control</strong> 기능이었다. 원본 세션을 텍스트 인계 없이 그대로 제어할 수 있지만, 실제로 따져 보니 두 가지 한계가 있었다.</p>
<table>
<thead>
<tr>
<th>비교 항목</th>
<th>Tailscale + 원격제어(화면 공유)</th>
<th>Antigravity <code>Remote Control</code></th>
</tr>
</thead>
<tbody><tr>
<td><strong>접속 클라이언트</strong></td>
<td>맥미니의 <strong>네이티브 Antigravity 앱</strong> 직접 조작</td>
<td><strong>웹 브라우저(<code>antigravity.google.com</code>) 전용</strong> (네이티브 앱에서 접속 불가)</td>
</tr>
<tr>
<td><strong>네트워크 경로·보안</strong></td>
<td>내 기기 ↔ 맥미니 <strong>사설 WireGuard P2P 터널</strong> (외부 노출 없음)</td>
<td>맥미니 ↔ <strong>Google 릴레이 서버</strong> ↔ 웹 브라우저 (외부 제어 경로 추가)</td>
</tr>
<tr>
<td><strong>제어 범위</strong></td>
<td>OS 전체 (Finder, 로컬 브라우저, macOS 권한 팝업 포함)</td>
<td>Antigravity 채팅 세션 내부로 한정 (로컬 GUI·권한 팝업 조작 불가)</td>
</tr>
<tr>
<td><strong>조작감</strong></td>
<td>픽셀 스트리밍 특성상 화질 저하·입력 지연 발생 가능</td>
<td>텍스트·데이터만 전송되어 로컬처럼 선명하고 빠름</td>
</tr>
</tbody></table>
<ul>
<li><strong>데스크톱 앱 클라이언트로 접속 불가</strong>: <code>Remote Control</code>의 클라이언트는 웹(<code>antigravity.google.com</code>)뿐이다. 브라우저의 PWA(Dock에 추가)로 단독 창처럼 띄울 수는 있지만, 로컬에 설치된 네이티브 Antigravity 앱 안에서 맥미니의 원격 세션을 여는 것은 지원하지 않는다. 또한 채팅창 밖의 로컬 브라우저(<code>ego-browser</code> 등)나 macOS 시스템 권한 승인 팝업은 제어할 수 없다.</li>
<li><strong>사설망을 벗어나는 제어 경로</strong>: Tailscale 안에서 닫혀 있는 화면 공유와 달리, <code>Remote Control</code>은 Google 릴레이 서버를 경유하는 역방향 터널을 열어 둔다. Google 계정 인증만으로 외부 웹에서 맥미니의 에이전트(파일·셸 권한)에 접근할 수 있는 공격 표면이 하나 더 생기는 셈이다.</li>
</ul>
<h3 id="3-결론-antigravity-앱-자체에서는-맥미니-원격-세션-이용-불가">3. 결론: Antigravity 앱 자체에서는 맥미니 원격 세션 이용 불가</h3>
<p>결국 맥미니(macOS)를 호스트로 두는 환경에서는 <strong>로컬 Antigravity 데스크톱 앱 자체로 원격 세션을 직접 연결해 이용할 수 있는 방법이 없다</strong>는 결론에 도달했다. <code>Connect over SSH</code>는 Linux 호스트 전용이고, <code>Remote Control</code>은 웹 전용인 데다 사설 Tailnet 바깥으로 제어 경로가 열리기 때문이다.</p>
<p>따라서 Antigravity 세션의 경우 내장 원격 기능을 억지로 쓰기보다, 맥미니 본체의 네이티브 앱에서 원본 세션을 그대로 돌리고 외부에서는 필요할 때만 <strong>Tailscale 기반 화면 공유(원격제어)</strong>로 접근하는 편이 보안과 네이티브 환경 유지 측면에서 더 현실적이었다.</p>
<hr />
<h2 id="codex-내장-기능으로-원격-접근하기">Codex 내장 기능으로 원격 접근하기</h2>
<p>반면 Codex는 macOS 호스트 제약을 받던 Antigravity와 달리, 맥북의 데스크톱 앱에 내장된 SSH 연결로 맥미니의 작업 폴더와 원본 세션을 직접 여는 구성이 가능했다.</p>
<h3 id="1-ssh-연결과-원격-작업-확인">1. SSH 연결과 원격 작업 확인</h3>
<p>맥북 Codex 앱에서 <strong>설정 → 연결 → SSH</strong>로 들어가, 기존 Tailscale 경유 SSH 별칭인 <code>macmini</code>를 추가한 뒤 맥미니의 <code>resume-wiki</code> 폴더를 열었다. 이 구성은 맥북에서 맥미니로 SSH 접속하는 것만 허용하고, <strong>이 Mac 제어</strong>와 <strong>다른 기기 제어</strong>는 꺼 두었다. 화면 공유용 VNC 터널도 이 작업에는 필요하지 않았다.</p>
<p>맥북 앱에서 <code>Respond to greeting</code> 채팅을 만들어 확인해 보니, 해당 채팅은 호스트가 <code>remote-ssh-discovered:macmini</code>인 원격 채팅으로 생성됐다. 파일을 읽고 명령을 실행한 기준 역시 맥북이 아니라 맥미니였다. 즉, 로컬 앱 UI에서 채팅을 시작하더라도 원격 SSH 대상으로 지정한 맥미니 호스트의 작업 폴더와 실행 환경을 그대로 사용하는 흐름이었다.</p>
<h3 id="2-같은-채팅을-두-앱에서-열었을-때의-동시-입력-제한">2. 같은 채팅을 두 앱에서 열었을 때의 동시 입력 제한</h3>
<p>이어서 기존 <code>채용공고 찾기</code> 채팅을 맥북 앱과 맥미니 쪽 Codex에서 동시에 열어 상태를 비교해 보았다. 맥미니 쪽에서도 기존 대화 내용은 그대로 볼 수 있었지만, 입력란에는 <strong>&quot;다른 앱에서 열려 있습니다&quot;</strong>, <strong>&quot;여기서 계속하려면 해당 위치에서 닫으세요.&quot;</strong>라는 안내가 나타났고 화면에는 <strong>다시 시도</strong>와 <strong>채팅 브랜치</strong> 선택지가 함께 제공됐다.</p>
<p>관찰된 동작만으로 보면 같은 원본 세션에 대해 두 곳에서 동시에 입력해 상태가 꼬이는 것을 막는 제한으로 보인다(내부 잠금 설계나 정확한 해제 조건까지는 단정하지 않는다). 중요한 점은 이 현상이 <strong>하나의 원본 세션을 양쪽이 공유하고 있기 때문에 입력만 제한한 사례</strong>라는 것이다. 원본 세션을 아예 다시 열지 못해 매번 새 세션을 만들고 텍스트 인계본을 붙여 넣던 Orca의 문제와는 성격이 정반대였다.</p>
<hr />
<h2 id="정리">정리</h2>
<p>여러 코딩 에이전트를 함께 쓰다 보면 모든 세션을 하나의 통합 앱에서 관리하고 싶어지지만, 통합 UI가 에이전트의 기존 세션을 <strong>실제로 재개(<code>load</code>/<code>resume</code>)하는지</strong>, 아니면 <strong>격리된 새 세션을 띄우고 이전 대화를 텍스트로 요약해 넘기는지</strong>는 직접 로그와 저장 경로를 까 보기 전까지 구분하기 어렵다.</p>
<p>세 도구의 세션 구조와 내장 원격 기능까지 모두 검증한 결과, 맥미니 중심의 최종 작업 환경은 아래와 같이 정리됐다.</p>
<table>
<thead>
<tr>
<th>도구</th>
<th>담당 역할</th>
<th>맥미니 세션 유지 및 외부(맥북) 접근 방식</th>
</tr>
</thead>
<tbody><tr>
<td><strong>Orca</strong></td>
<td><strong>일회성 오케스트레이션</strong></td>
<td>워크트리 분리·병렬 워커·교차 검토 등 결과물이 파일로 즉시 남고 세션은 버려도 되는 단발성 작업에만 사용</td>
</tr>
<tr>
<td><strong>Codex</strong></td>
<td><strong>장기·핵심 세션 (네이티브 SSH)</strong></td>
<td>맥미니 <code>~/.codex/</code> 원본 세션 유지. 밖에서는 맥북 앱의 <strong>내장 SSH 연결(<code>macmini</code>)</strong>로 직접 붙어 이어서 작업</td>
</tr>
<tr>
<td><strong>Antigravity</strong></td>
<td><strong>장기·핵심 세션 (본체 앱 + 화면 공유)</strong></td>
<td>맥미니 앱(<code>~/.gemini/antigravity/</code>)에서 원본 세션 유지. macOS SSH 호스트 미지원 및 웹 릴레이 한계로 외부에서는 <strong>Tailscale 화면 공유</strong>로 접근</td>
</tr>
</tbody></table>
