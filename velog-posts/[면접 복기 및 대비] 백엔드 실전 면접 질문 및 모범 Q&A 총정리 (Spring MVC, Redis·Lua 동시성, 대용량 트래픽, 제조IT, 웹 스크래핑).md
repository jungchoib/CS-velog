# [면접 복기 및 대비] 백엔드 실전 면접 질문 및 모범 Q&A 총정리 (Spring MVC, Redis·Lua 동시성, 대용량 트래픽, 제조IT, 웹 스크래핑)

- Link: https://velog.io/@jungchoi1/%EB%A9%B4%EC%A0%91-%EB%B3%B5%EA%B8%B0-%EB%B0%8F-%EB%8C%80%EB%B9%84-%EB%B0%B1%EC%97%94%EB%93%9C-%EC%8B%A4%EC%A0%84-%EB%A9%B4%EC%A0%91-%EC%A7%88%EB%AC%B8-%EB%B0%8F-%EB%AA%A8%EB%B2%94-QA-%EC%B4%9D%EC%A0%95%EB%A6%AC-Spring-MVC-RedisLua-%EB%8F%99%EC%8B%9C%EC%84%B1-%EB%8C%80%EC%9A%A9%EB%9F%89-%ED%8A%B8%EB%9E%98%ED%94%BD-%EC%A0%9C%EC%A1%B0IT-%EC%9B%B9-%EC%8A%A4%ED%81%AC%EB%9E%98%ED%95%91
- Published: Wed, 04 Nov 2026 15:18:24 GMT

<blockquote>
<p>최근 진행된 실제 기술 및 직무 면접에서 나온 핵심 질문들과 답변 가이드라인을 집대성한 면접 복기 및 대비 노트입니다.</p>
<ul>
<li><strong>Part 1</strong>: 화이트큐브(챌린저스) Web Scraping 및 백엔드 실전 질문 복기</li>
<li><strong>Part 2</strong>: 제조 IT 도메인(PLM/SCM/MES/ERP), 직무 태도, Spring MVC 전과정 요청/응답 라이프사이클</li>
<li><strong>Part 3</strong>: 대규모 트래픽 동시성 제어 및 URECA-Ace 쿠폰발급 시스템 심층 기술 Q&amp;A (Redis, Lua, Kafka, 부하테스트, 쿼리 튜닝)</li>
</ul>
</blockquote>
<hr />
<h1 id="part-1-화이트큐브챌린저스-web-scraping--백엔드-면접-복기">Part 1. 화이트큐브(챌린저스) Web Scraping &amp; 백엔드 면접 복기</h1>
<h2 id="1-해외-진출일본-rightarrow-미국-시-안티-스크래핑-및-기술적-과제-대응">1. 해외 진출(일본 $\rightarrow$ 미국) 시 안티 스크래핑 및 기술적 과제 대응</h2>
<ul>
<li><strong>질문</strong>: *&quot;회사가 일본에 이어 미국 등 해외 시장으로 진출할 때, 크롤링/스크래핑 관점에서 직면할 기술적 과제와 대응 방안은 무엇인가?&quot;*</li>
<li><strong>모범 답변</strong>:<ul>
<li><strong>과제</strong>:<ol>
<li><strong>글로벌 안티 스크래핑 강화</strong>: 아마존(Amazon US), 라쿠텐 등 해외 대형 커머스는 Cloudflare, Datadome, PerimeterX 등 지능형 봇 탐지 솔루션을 적용하여 핑거프린팅, 브라우저 챌린지(CAPTCHA), IP 평판 조회를 엄격하게 수행합니다.</li>
<li><strong>국가별 IP 로테이션 및 레이턴시</strong>: 국내와 달리 현지 거점의 Residential/Mobile 프록시 네트워크 확보가 필수적이며, 네트워크 레이턴시로 인한 수집 속도 저하가 발생합니다.</li>
<li><strong>데이터 구조 및 통화/단위 현지화</strong>: 통화($, ¥), 배송 정책, 관세 및 세금 표기 등 사이트별 DOM 구조와 정책이 상이합니다.</li>
</ol>
</li>
<li><strong>해결 방안</strong>:<ul>
<li><strong>수집 계층 분리</strong>: 정적 데이터(API/HTML)는 고속 HTTP 클라이언트(Go/Python)로 가볍게 처리하고, JS 렌더링이 필요한 페이지만 Headless 브라우저(Playwright 등)로 분기하는 하이브리드 수집 구조 구축.</li>
<li><strong>스마트 프록시 풀 관리</strong>: IP 차단 발생 시 즉시 감지하여 백오프(Backoff) 및 IP 로테이션을 자동화하고, 서버 부하를 유발하지 않도록 요청 간격을 동적으로 조절하는 '지속 가능한 수집' 정책 준수.</li>
<li><strong>DOM 이상 감지 파이프라인</strong>: 수집 데이터의 스키마 및 Null 비율을 모니터링하여 사이트 구조 변경 시 즉각 엔지니어에게 알람을 전송하고 이전 정상 데이터를 폴백으로 제공.</li>
</ul>
</li>
</ul>
</li>
</ul>
<h2 id="2-ai-도구-활용-및-리눅스-shell--git-협업-역량">2. AI 도구 활용 및 리눅스 Shell / Git 협업 역량</h2>
<ul>
<li><strong>질문</strong>: *&quot;평소 개발 시 AI 도구(Claude Code 등)를 어떻게 활용하며, 리눅스 셸과 Git을 통한 협업 역량은 어느 정도인가?&quot;*</li>
<li><strong>모범 답변</strong>:<ul>
<li><strong>AI 도구 활용</strong>: AI의 답변을 맹신하지 않고, 입력 데이터의 정합성을 먼저 갖추는 용도로 씁니다. 실제로 프로필과 이력 데이터를 체계적으로 구조화한 뒤 AI에게 초안 생성을 맡기고, 사실 관계 충돌 시 AI가 임의 판단하지 않고 사용자에게 질문하도록 설계한 '자소서메이트' 도구를 직접 만들어 활용했습니다.</li>
<li><strong>Shell &amp; Git</strong>: 42서울에서 C언어로 <code>minishell</code>을 바닥부터 구현하며 POSIX 시스템 콜, 파이프(<code>|</code>), 리다이렉션(<code>&lt;, &gt;</code>), 프로세스 제어(fork/exec) 메커니즘을 깊이 체득했습니다. Git Flow 브랜치 전략을 준수하고, 팀 프로젝트 시 Git Hook을 도입해 커밋 컨벤션을 강제하며 코드 리뷰 기반으로 안정적인 협업을 수행해 왔습니다.</li>
</ul>
</li>
</ul>
<h2 id="3-페이백-커머스에서-상품-랭킹·리뷰-수-데이터-신뢰성-증명">3. 페이백 커머스에서 상품 랭킹·리뷰 수 데이터 신뢰성 증명</h2>
<ul>
<li><strong>질문</strong>: *&quot;페이백 커머스 모델에서 브랜드사에게 제공하는 순위 및 리뷰 수 데이터의 신뢰성을 어떻게 엔지니어링 관점에서 보장하는가?&quot;*</li>
<li><strong>모범 답변</strong>:<ul>
<li><strong>검증 파이프라인 구축</strong>: 크롤러가 수집한 원천 데이터를 즉시 서비스 DB에 넣지 않고, '수집 $\rightarrow$ 정제 $\rightarrow$ 검증 $\rightarrow$ 적재'의 파이프라인을 거칩니다.</li>
<li><strong>이상치 탐지(Anomaly Detection)</strong>: 특정 상품의 리뷰 수나 순위가 단기간에 비정상적으로 급증/급감할 경우(리뷰 워싱, 어뷰징 의심), 전일/전주 이동평균과 비교하여 임계치를 넘으면 검증 큐로 분기합니다.</li>
<li><strong>교차 검증 및 스냅샷</strong>: 수집 당시의 원천 응답(DOM/JSON) 해시값과 타임스탬프를 보관하여, 광고주가 데이터의 무결성에 대해 소명 요청을 할 경우 언제든 재현·증명할 수 있는 감사 로그(Audit Log)를 유지합니다.</li>
</ul>
</li>
</ul>
<h2 id="4-dom-구조-불안정-및-봇-차단-시-안정적인-데이터-수급-방안">4. DOM 구조 불안정 및 봇 차단 시 안정적인 데이터 수급 방안</h2>
<ul>
<li><strong>질문</strong>: *&quot;타겟 사이트의 DOM 변경이나 봇 차단으로 데이터가 불안정할 때 어떻게 지속 가능한 수집을 유지하는가?&quot;*</li>
<li><strong>모범 답변</strong>:<ul>
<li><strong>복원력 있는 파서 설계</strong>: 절대 경로 XPath나 취약한 CSS 클래스 대신, 변하지 않는 데이터 속성(<code>data-*</code>), 메타 태그(<code>og:description</code>), JSON-LD 스크립트 태그를 우선 추출하도록 파서를 설계합니다.</li>
<li><strong>재시도 및 서킷 브레이커</strong>: 일시적 차단이나 서버 오류(HTTP 429, 503) 시 Exponential Backoff와 Jitter를 적용해 재시도하고, 지속적 장애 시 서킷 브레이커를 열어 불필요한 트래픽 낭비를 막고 캐시된 최신 데이터를 서빙합니다.</li>
</ul>
</li>
</ul>
<h2 id="5-조직문화-및-가치관-hard-×-long-×-smart-노력↑-잘↑-vs-노력↑-잘↓">5. 조직문화 및 가치관: Hard × Long × Smart (노력↑ 잘↑ vs 노력↑ 잘↓)</h2>
<ul>
<li><strong>질문</strong>: *&quot;노력도 많이 하고 일도 잘하는 동료(노력↑ 잘↑)와, 노력은 정말 많이 하지만 성과가 안 나오는 동료(노력↑ 잘↓)를 어떻게 바라보는가?&quot;*</li>
<li><strong>모범 답변</strong>:<ul>
<li>&quot;화이트큐브의 'Hard × Long × Smart'에서 'Smart'는 혼자서만 똑똑한 것이 아니라 올바른 방향으로 역량을 집중하는 것이라고 생각합니다.</li>
<li><code>노력↑ 잘↓</code>인 동료는 문제 해결에 대한 간절함과 태도(Hard/Long)는 갖추어져 있으므로, 방향성(Smart)을 점검해 줄 필요가 있습니다. 저 역시 부트캠프나 인턴 시절 혼자 삽질하며 시간을 쏟기보다 팀원들과 조기에 공유하고 가이드를 맞췄을 때 훨씬 빠르게 성과로 이어졌던 경험이 있습니다.</li>
<li>동료가 비효율적인 방식으로 고군분투하고 있다면, 문제의 원인을 쪼개어보고(Divide &amp; Conquer) 제가 도울 수 있는 지점이나 접근법을 공유하여 원 팀(One Team)으로서 성과를 낼 수 있도록 돕겠습니다.&quot;</li>
</ul>
</li>
</ul>
<h2 id="6-역질문-및-확인된-개발-현황">6. 역질문 및 확인된 개발 현황</h2>
<ul>
<li><strong>조직 규모</strong>: 전사 약 40명, 프론트엔드 + 백엔드 개발자 5명 내외, 기획/PM 구성.</li>
<li><strong>업무 프로세스</strong>: 비즈니스 기획 미팅 $\rightarrow$ 매일 데일리 스크럼 $\rightarrow$ 이슈 발생 시 즉시 투명하게 공유하고 담당자(DRI, Directly Responsible Individual)가 오너십을 갖고 주도적으로 해결 $\rightarrow$ 운영 기획을 크롤러 파이프라인에 반영.</li>
<li><strong>기술 환경</strong>: 무거운 워크플로우 툴(Airflow 등)보다는 비용과 시간을 절약하며 최소 기능 제품(MVP)을 빠르게 배포하고 검증하는 경량화된 실행력 중시.</li>
</ul>
<hr />
<h1 id="part-2-제조-it-도메인--spring-mvc-전과정-라이프사이클">Part 2. 제조 IT 도메인 &amp; Spring MVC 전과정 라이프사이클</h1>
<h2 id="1-제조-it-핵심-4대-시스템-plm-scm-mes-erp">1. 제조 IT 핵심 4대 시스템 (PLM, SCM, MES, ERP)</h2>
<ul>
<li><strong>PLM (Product Lifecycle Management)</strong>: 제품의 기획, 디자인, 설계(CAD), 부품구성표(BOM) 생성부터 단종까지의 제품 수명주기 전 과정을 관리하는 시스템.</li>
<li><strong>SCM (Supply Chain Management)</strong>: 원자재 공급사 선정, 자재 발주, 조달, 물류, 완제품 유통 및 납품에 이르는 공급망 전체의 흐름을 최적화하는 시스템.</li>
<li><strong>MES (Manufacturing Execution System)</strong>: 공장 현장의 작업 지시, 생산 공정 진척, 설비 가동 상태, 품질 검사, 수율 추적 등을 실시간으로 통제하고 기록하는 생산실행시스템.</li>
<li><strong>ERP (Enterprise Resource Planning)</strong>: 생산 계획, 자재 소요량, 영업 수주, 인사, 재무·회계 등 기업 전사의 자원 데이터를 하나로 통합하여 원가 계산 및 경영 지표를 산출하는 시스템.</li>
<li><strong>연계 흐름</strong>:
$$\text{PLM (설계·BOM)} \longrightarrow \text{SCM (자재 발주·납품)} \longrightarrow \text{MES (공장 생산 실적·수율)} \longrightarrow \text{ERP (원가 산출·회계 결산)}$$</li>
</ul>
<h2 id="2-직무-적합도-및-컬처-압박-질문-대처">2. 직무 적합도 및 컬처 압박 질문 대처</h2>
<ul>
<li><strong>&quot;원하는 개발 외에 사내 전산 유지보수나 다른 업무를 하게 되면?&quot;</strong>:<ul>
<li>&quot;현업 도메인(생산/물류/회계)을 깊이 이해하지 못하는 엔지니어는 결코 좋은 시스템을 개발할 수 없다고 생각합니다. 사내 전산 유지보수와 현장 지원은 비즈니스의 데이터 흐름과 현업의 페인포인트를 가장 빠르게 배울 수 있는 기회이므로 적극적으로 임하겠습니다.&quot;</li>
</ul>
</li>
<li><strong>&quot;추가 근무(야근/특근)나 지방 공장 출장은?&quot;</strong>:<ul>
<li>&quot;24시간 가동되는 제조 라인에서 IT 시스템은 1초의 중단도 막대한 생산 손실로 이어지는 '생명선'임을 잘 알고 있습니다. 안정적인 라인 셋업과 긴급 장애 대응을 위한 추가 근무나 현장 출장은 당연한 책임으로 받아들이고 적극적으로 참여하겠습니다.&quot;</li>
</ul>
</li>
<li><strong>&quot;반도체 뜨니까 지원한 거 아니냐?&quot;</strong>:<ul>
<li>&quot;단순히 산업 트렌드를 좇은 것이 아닙니다. 반도체 장비/제조 공정은 초정밀 미세 단위로 관리되어야 하므로 데이터의 단 1건 누락이나 오차도 치명적입니다. 저는 프로젝트에서 300만 건 규모의 데이터 정합성을 검증하고 0건의 오류를 지켜낸 경험이 있습니다. 이러한 집요한 데이터 무결성 추구 역량이 극한의 신뢰성을 요구하는 반도체 제조 IT 환경에 가장 적합하다고 확신해 지원했습니다.&quot;</li>
</ul>
</li>
</ul>
<h2 id="3-spring-mvc-전체-요청응답-라이프사이클-구술-완벽-가이드">3. Spring MVC 전체 요청/응답 라이프사이클 (구술 완벽 가이드)</h2>
<pre><code>[클라이언트 HTTP 요청]
   │
   ▼
[1. Web Server (Nginx)] ──&gt; 리버스 프록시, SSL 종단, 정적 파일 처리
   │
   ▼ ── [Servlet Container (Tomcat / WAS) 진입]
[2. 서블릿 Filter 체인] ──&gt; 인코딩(UTF-8), XSS 방어
   │
   ▼
[3. Spring Security Filter Chain] (DelegatingFilterProxy)
   │ ──&gt; JWT 토큰 검증 또는 Session 조회 ──&gt; 인증 성공 시 SecurityContextHolder에 저장
   ▼
[4. DispatcherServlet] ──&gt; Spring MVC의 중앙 프론트 컨트롤러
   │
   ├──&gt; 5. HandlerMapping : &quot;요청 URL을 처리할 Controller 메서드 탐색&quot;
   ├──&gt; 6. HandlerAdapter : &quot;선택된 Controller를 실행할 어댑터 탐색&quot;
   │
   ▼ ── [Spring MVC Interceptor 진입]
[7. HandlerInterceptor - preHandle()] ──&gt; 컨트롤러 호출 전 공통 인가 체크, 로깅
   │
   ▼
[8. Controller] ──&gt; @RequestBody 바인딩, @Valid 유효성 검증, Service 호출
   │
   ▼
[9. Service Layer] ──&gt; @Transactional 트랜잭션 시작, 핵심 비즈니스 로직 처리
   │
   ▼
[10. Repository / DAO] ──&gt; Spring Data JPA, MyBatis 등을 통해 영속성 컨텍스트 관리
   │
   ▼
[11. Database] ──&gt; HikariCP 커넥션 풀을 통해 SQL 쿼리 실행 및 결과 반환
   │
   ▼ ──────────────── [역방향 응답 흐름 시작]
[10. Repository] ──&gt; DB ResultSet을 Entity / DTO 객체로 변환
   │
   ▼
[9. Service] ──&gt; 트랜잭션 정상 커밋 (또는 예외 시 롤백)
   │
   ▼
[8. Controller] ──&gt; 응답 객체(ResponseEntity&lt;ResponseDto&gt;) 반환
   │
   ▼
[7. HandlerInterceptor - postHandle()] ──&gt; 컨트롤러 실행 직후, 후처리 작업
   │
   ▼
[4. DispatcherServlet]
   │ ──&gt; REST API: HttpMessageConverter(Jackson)가 DTO를 JSON으로 직렬화
   │ ──&gt; MVC View: ViewResolver가 View 템플릿(HTML) 렌더링
   ▼
[7. HandlerInterceptor - afterCompletion()] ──&gt; 뷰 렌더링/직렬화 완료 후 리소스 정리
   │
   ▼ ── [스프링 영역 탈출, 서블릿 컨테이너 역방향]
[2. 서블릿 Filter 역방향] ──&gt; doFilter() 이후 공통 로깅, 압축
   │
   ▼
[1. Web Server (Nginx)] ──&gt; 최종 HTTP Response (200 OK, JSON) 전송
   │
   ▼
[클라이언트 수신]</code></pre><hr />
<h1 id="part-3-대규모-동시성-제어--ureca-ace-쿠폰발급-시스템-기술-qa">Part 3. 대규모 동시성 제어 &amp; URECA-Ace 쿠폰발급 시스템 기술 Q&amp;A</h1>
<h2 id="q1-하드웨어의-한계를-벗어나기-위한-소프트웨어적-처리란">Q1. 하드웨어의 한계를 벗어나기 위한 소프트웨어적 처리란?</h2>
<ul>
<li><strong>핵심 개념</strong>: 단일 서버의 CPU, Memory, Disk I/O를 증설하는 <strong>Scale-Up은 물리적 한계와 기하급수적인 비용 문제</strong>에 부딪힙니다. 따라서 소프트웨어 아키텍처 레벨에서 병목을 분산하는 기법이 필수적입니다.</li>
<li><strong>구체적 기법</strong>:<ol>
<li><strong>인메모리 캐싱 및 원자적 연산</strong>: 디스크 기반 RDBMS 접근을 최소화하고, Redis와 같은 인메모리 저장소에서 트래픽의 90% 이상을 선제 처리.</li>
<li><strong>비동기 큐 및 Write-Behind 패턴</strong>: 실시간 트래픽 피크 시 즉각적인 DB 쓰기를 지양하고, Redis Stream이나 Kafka에 이벤트를 적재한 후 컨슈머가 DB 허용 용량에 맞추어 완만하게 일괄 쓰기(Batch Insert).</li>
<li><strong>쿼리 최적화 및 Filter Push-Down</strong>: 서브쿼리나 조인 시 데이터 전체를 읽지 않고 인덱스를 활용해 계산 대상을 선제 축소.</li>
</ol>
</li>
</ul>
<h2 id="q2-멀티스레드-동시성-환경에서-정합성을-유지하기-위한-다양한-방식-luaredis-stream-외-대안">Q2. 멀티스레드 동시성 환경에서 정합성을 유지하기 위한 다양한 방식 (Lua/Redis Stream 외 대안)</h2>
<ol>
<li><strong>DB 단자 원자적 Update (CAS)</strong>:<ul>
<li>쿼리: <code>UPDATE coupon SET stock = stock - 1 WHERE id = ? AND stock &gt; 0;</code></li>
<li>장점: 별도 락 없이 DB 엔진의 Row 단위 쓰기 락만으로 수량 초과를 원천 방지.</li>
<li>단점: 대규모 트래픽 시 모든 스레드가 DB에 직접 경합하므로 DB CPU 병목 발생.</li>
</ul>
</li>
<li><strong>분산 락 (Distributed Lock - Redisson)</strong>:<ul>
<li>Redis의 Pub/Sub 기반 분산 락을 사용하여 임계 영역(Critical Section)을 분산 환경에서 1개 스레드만 진입하도록 제어.</li>
<li>장점: 여러 서버 간 락 획득/반환을 안전하게 보장, 스핀 락 부하 없음.</li>
<li>단점: 락 획득 대기 시간으로 인해 처리량(TPS)이 저하될 수 있음.</li>
</ul>
</li>
<li><strong>DB 비관적 락 (Pessimistic Lock)</strong>:<ul>
<li><code>SELECT stock FROM coupon WHERE id = ? FOR UPDATE;</code></li>
<li>장점: 완벽한 데이터 무결성 보장.</li>
<li>단점: 동시 요청 증가 시 데드락(Deadlock) 위험 및 Connection Pool 고갈.</li>
</ul>
</li>
<li><strong>DB 낙관적 락 (Optimistic Lock)</strong>:<ul>
<li><code>@Version</code> 컬럼을 활용한 충돌 감지.</li>
<li>장점: 락을 잡지 않아 충돌이 적은 환경에서 뛰어난 성능.</li>
<li>단점: 선착순처럼 충돌이 빈번한 환경에서는 롤백 및 재시도 폭풍(Retry Storm)으로 시스템 붕괴.</li>
</ul>
</li>
<li><strong>메시지 큐 기반 단일 컨슈머 직렬화</strong>:<ul>
<li>요청을 Kafka의 특정 파티션에 유저 ID/이벤트 ID 키로 전달하고, 단일 컨슈머가 순차적으로 처리하여 동시성 자체를 제거.</li>
</ul>
</li>
</ol>
<h2 id="q3-redis-stream과-lua-script의-장점과-단점">Q3. Redis Stream과 Lua Script의 장점과 단점</h2>
<ul>
<li><strong>Lua Script</strong>:<ul>
<li><strong>장점</strong>: Redis 단일 스레드 내에서 여러 명령을 원자적(Atomic)으로 묶어 실행하므로 중간에 Race Condition이 발생하지 않으며, 여러 연산을 1번의 네트워크 RTT로 처리.</li>
<li><strong>단점</strong>: 실행 중 에러 발생 시 <strong>자동 롤백이 지원되지 않음</strong>. 스크립트 실행 시간이 길어지면 Redis 전체가 블로킹됨.</li>
</ul>
</li>
<li><strong>Redis Stream</strong>:<ul>
<li><strong>장점</strong>: 초고속 인메모리 메시지 브로커, Consumer Group 지원으로 부하 분산 가능, ACK 및 PEL(Pending Entries List)을 통한 메시지 유실 방지.</li>
<li><strong>단점</strong>: 메모리 점유도가 높아 지속적인 메시지 정리(XTRIM)가 필수적이며, Kafka에 비해 장기 디스크 보존 및 대규모 파티셔닝 확장에 한계.</li>
</ul>
</li>
</ul>
<h2 id="q4-만약-redis를-사용하지-않았다면-어떤-방식을-선택했을-것인가">Q4. 만약 Redis를 사용하지 않았다면 어떤 방식을 선택했을 것인가?</h2>
<ul>
<li><strong>답변</strong>:<ul>
<li>&quot;만약 Redis를 사용할 수 없는 제약이 있었다면, <strong>'DB 원자적 조건문 Update + DB 유니크 복합 인덱스'</strong> 방식을 1차로 적용하고, 앞단에 <strong>Kafka 기반의 대기열 큐</strong>를 배치했을 것입니다.</li>
<li><code>UPDATE coupon SET stock = stock - 1 WHERE id = 1 AND stock &gt; 0</code> 쿼리로 동시성 초과 발급을 방지하고, <code>UNIQUE(event_id, user_id)</code>로 1인 1매 중복을 DB 단에서 원천 차단합니다. 트래픽 피크는 Kafka 큐로 흡수하여 DB 커넥션 풀이 고갈되지 않도록 제어했을 것입니다.&quot;</li>
</ul>
</li>
</ul>
<h2 id="q5-db-낙관적-락-vs-비관적-락의-장단점-및-최종적으로-redis를-선택한-이유">Q5. DB 낙관적 락 vs 비관적 락의 장단점 및 최종적으로 Redis를 선택한 이유</h2>
<ul>
<li><strong>낙관적 락의 치명적 한계</strong>: 선착순 1만 장에 2만~5만 명이 몰리는 환경에서는 <strong>충돌율이 90% 이상</strong>입니다. 충돌 시 수만 번의 예외 발생과 롤백, 재시도가 발생하여 DB 커넥션 풀이 즉시 고갈됩니다.</li>
<li><strong>비관적 락의 치명적 한계</strong>: 트랜잭션이 끝날 때까지 행 락(<code>FOR UPDATE</code>)을 잡고 있어 대기 스레드가 급증하고 TPS가 바닥으로 떨어집니다.</li>
<li><strong>Redis 선택 이유</strong>:<ul>
<li>초당 수만 건의 요청을 RDBMS 디스크에 부딪히게 하지 않고, <strong>인메모리 O(1) 연산으로 재고 차감과 중복 체크를 밀리초 단위로 끝내기 위함</strong>입니다. 승인된 요청만 비동기 Stream을 통해 DB에 완만하게 적재(Write-Behind)함으로써 시스템 전체의 가용성을 극대화할 수 있었습니다.</li>
</ul>
</li>
</ul>
<h2 id="q6-redis-stream과-lua-script의-자동-복구-기능-부재-문제를-어떻게-발견했는가">Q6. Redis Stream과 Lua Script의 자동 복구 기능 부재 문제를 어떻게 발견했는가?</h2>
<ul>
<li><strong>답변</strong>:<ul>
<li>&quot;Redis 공식 문서와 테스트베드 검증 과정에서 확인했습니다. RDBMS 트랜잭션과 달리, Redis Lua 스크립트는 문법 에러는 실행 전에 컴파일되어 거르지만, <strong>런타임 에러(예: 키 타입 불일치, 메모리 부족 OOM 등)가 발생하면 이전 실행된 명령이 롤백되지 않고 그대로 커밋 상태로 남는다</strong>는 치명적인 한계를 파악했습니다.</li>
<li>또한 Redis Stream 컨슈머 워커가 메시지를 가져간 후 DB 적재 중 크래시가 나면 해당 메시지는 ACK를 받지 못해 PEL(Pending Entries List)에 고아 상태로 갇히게 되는 복구 공백을 확인했습니다.&quot;</li>
</ul>
</li>
</ul>
<h2 id="q7-그-해결책으로-redispcall을-사용한-과정과-상세-메커니즘">Q7. 그 해결책으로 <code>redis.pcall</code>을 사용한 과정과 상세 메커니즘</h2>
<ul>
<li><p><strong><code>redis.call</code> vs <code>redis.pcall</code></strong>:</p>
<ul>
<li><code>redis.call</code>: 명령 실패 시 즉시 스크립트 실행을 중단하고 상위로 예외를 던짐 $\rightarrow$ 앞서 실행된 재고 차감 명령 등이 롤백되지 못함.</li>
<li><code>redis.pcall</code>: 명령 실패 시에도 스크립트를 중단하지 않고, Lua 에러 테이블(<code>{ err = &quot;error message&quot; }</code>)을 반환하여 스크립트 흐름을 유지함.</li>
</ul>
</li>
<li><p><strong>구체적 보상 트랜잭션 구현</strong>:</p>
<pre><code class="language-lua">-- 1. 재고 차감
local decr_res = redis.pcall('DECR', KEYS[1])
if type(decr_res) == 'table' and decr_res.err then
    return { err = &quot;STOCK_DECR_FAILED&quot; }
end

-- 2. 스트림 발행
local stream_res = redis.pcall('XADD', KEYS[2], '*', 'userId', ARGV[1])
if type(stream_res) == 'table' and stream_res.err then
    -- [수동 롤백 / 보상 트랜잭션] 앞서 차감한 재고를 다시 원복
    redis.pcall('INCR', KEYS[1])
    return { err = &quot;STREAM_ADD_FAILED_ROLLBACK_DONE&quot; }
end

return { ok = &quot;SUCCESS&quot; }</code></pre>
</li>
</ul>
<h2 id="q8-redis와-kafka를-동시에-사용하는-이유">Q8. Redis와 Kafka를 동시에 사용하는 이유</h2>
<ul>
<li><strong>역할의 분리와 책임</strong>:<ul>
<li><strong>Redis</strong>: 초고속 인메모리 연산으로 실시간 재고 차감, 중복 요청 필터링(Gatekeeper) 수행.</li>
<li><strong>Kafka</strong>: 영구적인 디스크 보존, 거대한 처리량, 다수의 독립적인 서비스(주문, 결제, 정산, 알림, 통계 등)로 이벤트를 팬아웃(Fan-out)하여 전달하는 전사 이벤트 백본.</li>
</ul>
</li>
<li><em>프로젝트 실제 사실</em>: URECA-Ace 프로젝트에서는 팀 차원에서 인프라 복잡도를 낮추기 위해 Kafka를 최종 도입하지 않고 Redis Stream으로 단일화하여 검증했습니다.</li>
</ul>
<h2 id="q9-둘-중에-하나만-쓴다면-어떤-것을-쓸-것이고-그-이유">Q9. 둘 중에 하나만 쓴다면 어떤 것을 쓸 것이고 그 이유</h2>
<ul>
<li><strong>선택</strong>: <strong>Redis</strong></li>
<li><strong>이유</strong>:<ul>
<li>&quot;선착순 쿠폰 발급이라는 특정 도메인에서는 <strong>'원자적 재고 차감'과 '비동기 큐'</strong> 두 가지가 모두 필요합니다.</li>
<li>Kafka는 고성능 이벤트 브로커이지만, 자체적으로 단일 키에 대한 원자적 인메모리 재고 차감 기능을 제공하지 않으므로 결국 앞단이나 뒷단에 별도의 저장소가 필요합니다.</li>
<li>반면 Redis는 Lua 스크립트를 통한 O(1) 원자적 재고 제어와, Redis Stream을 통한 Consumer Group 기반 비동기 큐잉을 단일 인프라로 모두 해결할 수 있어 운영 복잡도와 인프라 비용을 최소화할 수 있습니다.&quot;</li>
</ul>
</li>
</ul>
<h2 id="q10-부하-테스트-진행-방식과-핵심-모니터링-지표">Q10. 부하 테스트 진행 방식과 핵심 모니터링 지표</h2>
<ul>
<li><strong>진행 방식</strong>: nGrinder 및 k6를 활용하여 가상 사용자(VUser)를 1,000에서 20,000까지 단계적으로 램프업(Ramp-Up)하며 동시 요청 부하 주입.</li>
<li><strong>핵심 지표</strong>:<ol>
<li><strong>TPS (Transactions Per Second)</strong>: 초당 성공 처리량.</li>
<li><strong>Latency (p95, p99)</strong>: 평균 응답 속도뿐만 아니라 꼬리 지연 시간(Tail Latency) 모니터링.</li>
<li><strong>Error Rate</strong>: HTTP 5xx 및 타임아웃 발생률.</li>
<li><strong>Connection Pool 사용률</strong>: HikariCP Active / Idle 커넥션 추이 및 커넥션 대기 시간.</li>
<li><strong>MySQL 내부 메트릭</strong>: <code>Created_tmp_disk_tables</code> (디스크 임시 테이블 생성 횟수), Slow Query 발생 여부.</li>
</ol>
</li>
</ul>
<h2 id="q11-부하-테스트-결과를-보고-어떻게-개선했는가">Q11. 부하 테스트 결과를 보고 어떻게 개선했는가?</h2>
<ol>
<li><strong>Redis Stream 비동기 적재 전환</strong>: 초기 동기 DB 저장 시 커넥션 풀 고갈로 TPS가 급락하던 현상을, Redis Stream 기반 Write-Behind로 전환하여 DB 부하를 완전 격리.</li>
<li><strong>정합성 검증 쿼리 서브쿼리 Push-Down (이슈 #90)</strong>:<ul>
<li><strong>원인</strong>: 300만 건 이력 검증 시, 이벤트 조건이 윈도우 함수(LAG) 바깥에 있어 MySQL이 전체 300만 건을 메모리/디스크로 읽고 정렬한 뒤에야 필터링함 $\rightarrow$ <code>Created_tmp_disk_tables</code> 3개 발생 및 14.5초 소요.</li>
<li><strong>해결</strong>: 쿠폰 하나에 불변인 <code>event_id</code> 컬럼 필터를 윈도우 함수 서브쿼리 내부로 Push-Down하여 인덱스를 타도록 개선.</li>
<li><strong>결과</strong>: 계산 대상이 120만 행에서 6천 행으로 급감, 디스크 임시 테이블 0개 달성, 실행 시간 <strong>14.5초 $\rightarrow$ 0.02초 (720배 단축)</strong>.</li>
</ul>
</li>
<li><strong>복구 실행 시 트랜잭션 청크 분할</strong>: 위반 데이터 복구 시 전체를 하나의 트랜잭션으로 묶지 않고 500개 단위 청크로 분할하여 <code>@Transactional(REQUIRES_NEW)</code>로 격리함으로써 락 경합 방지.</li>
</ol>
