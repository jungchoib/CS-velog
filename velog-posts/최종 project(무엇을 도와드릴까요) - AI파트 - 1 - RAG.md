# 최종 project(무엇을 도와드릴까요) - AI파트 - 1 - RAG

- Link: https://velog.io/@jungchoi1/%EC%B5%9C%EC%A2%85-project%EB%AC%B4%EC%97%87%EC%9D%84-%EB%8F%84%EC%99%80%EB%93%9C%EB%A6%B4%EA%B9%8C%EC%9A%94-1-%EC%B5%9C%EA%B7%BC%EC%A0%91-%EB%A7%A4%EC%9E%A5-%EA%B2%80%EC%83%89-PostGis
- Published: Thu, 08 Oct 2026 05:56:13 GMT

<h1 id="전체-시나리오">전체 시나리오</h1>
<ul>
<li>접수 담당(<strong>chat</strong>) → 분류 담당(<strong>intent</strong>) → 상담 진행 담당(<strong>consult</strong>) → 자료 검색 담당(<strong>faq</strong>) → 답변 작성·검수 담당(<strong>rag</strong>)</li>
</ul>
<hr />
<h2 id="화면에서-전송">화면에서 전송</h2>
<p>세션 생성 → 질문 POST → executionId 수신</p>
<h3 id="sseserver-sent-events">SSE(Server-Sent Events)</h3>
<ul>
<li>HTTP 연결을 열어 두고 서버가 브라우저에 이벤트를 보내는 방식</li>
<li>LLM 답변 생성 실시간으로 쏴주는 역할</li>
<li>SSE서버가 pub, Client가 해당 SSE를 sub한다.</li>
</ul>
<hr />
<h2 id="질문·실행-저장">질문·실행 저장</h2>
<p>커밋 후 백그라운드 처리 시작</p>
<h3 id="table">Table</h3>
<h4 id="session">Session</h4>
<ul>
<li>대화방 하나<h4 id="message">Message</h4>
</li>
<li>사용자 질문 또는 서버의 답변 한 건(질문/대답[메세지종류]), 전송완료, 전달 메세지원본, 메세지 순서)<h4 id="execution">Execution</h4>
</li>
<li>질문 한 건을 처리하는 작업의 생명주기(AI 처리 완료여부/error)</li>
<li>ex) <code>execution 201: 질문 101을 처리해서 답변 102를 만들었다.</code><h4 id="generation">Generation</h4>
</li>
<li>모델 호출(Execution)의 한 시도</li>
<li>ex) <code>ROUTING</code>, <code>RAG_ANSWER</code>, (토큰 받기)<code>TIMEOUT</code>/<code>SUCCESS</code>, <code>NO_EVIDENCE</code>(인사말등 사전 ruleBase로 아에 AI사용 판단조차 안하면 <code>NO_EVIDENCE</code>조차 아님)<h4 id="consultrequest">ConsultRequest</h4>
</li>
<li>상담 목적(intent)과 조건을 이어가는 단위</li>
<li>ex) 유심매장 찾아줘 -&gt; 어느지역? -&gt; 강남 -&gt; 강남 매장list</li>
</ul>
<hr />
<hr />
<h2 id="발화·의도-분석">발화·의도 분석</h2>
<p>기본 대화, 후속 조건 응답, FAQ·매장 분류</p>
<h2 id="상담-진행-판단">상담 진행 판단</h2>
<p>정보 부족이면 되묻고, 준비됐으면 다음 단계</p>
<h2 id="faq-검색">FAQ 검색</h2>
<p>질문 임베딩 → 두 벡터 검색 → 최대 3개</p>
<h2 id="답변-생성">답변 생성</h2>
<p>FAQ Q/A·고객 조건·원문을 모델에 전달</p>
<h2 id="검증">검증</h2>
<p>FAQ 답변(A)을 기준으로 잘못된 문장 차단·수정</p>
<h2 id="저장-후-전달">저장 후 전달</h2>
<p>최종 답변 DB 커밋 → SSE → 화면이 기록 재조회</p>
<h2 id="사후-작업">사후 작업</h2>
<p>근거 저장·요약·제목·피드백·실행 추적</p>
<h3 id="테이블-저장과-llm이벤트-시나리오">테이블 저장과 llm이벤트 시나리오</h3>
<pre><code>대화방 생성 시
  └─ [DB] ChatSession 저장

사용자가 질문을 보냄
  ① [DB] USER 질문 메시지 저장
  ② [DB] ChatExecution을 RUNNING으로 저장
  ③ 처리 이벤트 발행(AFTER_COMMIT 제출 등록) + DB COMMIT 성공 → AFTER_COMMIT에서 작업 제출

백그라운드 처리
  ④ Rule-based 기본 대화 확인
     ├─ 인사 등 → 고정 답변 저장 + 실행 완료 → SSE 전송
     └─ 일반 질문 → 아래 진행

  ⑤ 문맥 해석·LLM 라우팅
  ⑥ [DB] 라우팅 결과(intent등)·상담 요청 저장
  ⑦ FAQ 검색: 임베딩 모델 호출 + DB 벡터 검색
  ⑧ 필요한 조건이 부족하면 되묻기 답변 저장 후 종료
  ⑨ [DB] 생성 중인 ASSISTANT 답변 메시지 생성
 (⑩ 사전 근거 검사 — 설정을 켠 경우 LLM 호출)
  ⑪ 근거를 넣어 LLM 답변 생성
  ⑫ 생성된 답변을 코드로 검증(가드)
  ⑬ [DB] 답변 내용 저장 + Execution을 COMPLETED로 갱신
  ⑭ 저장된 최종 답변·완료 이벤트를 SSE로 전달</code></pre><ul>
<li>사전근거 검사란<pre><code>저장된 FAQ 한 쌍
Q: 유심 재발급 비용은 얼마인가요?
A: 유심 재발급 비용은 7,700원입니다.
</code></pre></li>
</ul>
<p>사용자의 질문
Q: 유심 재발급 비용을 카드로 결제할 수 있나요?</p>
<p>```</p>
<ul>
<li>사전 근거 검사: 카드로 결제가능 언급X -&gt; (가짜)답변생성 X</li>
<li>위의 검사가 OFF면 <strong>답변 생성 LLM</strong>이 사전 근거 검사까지 해서 환각으로 인해 카드로 결제할 수 있다고 가짜로 대답 할 수도 있다.<ul>
<li>하지만 이거는 가드(RuleBase)로 막히기 때문에 두번 LLM호출보다 빨라서 선택</li>
</ul>
</li>
</ul>
