# [TIL - 261013] (최종 project) 무도(무엇을 도와드릴까요) - '무러바라' 페르소나, 멀티턴(인사/감사등은 배제)

- Link: https://velog.io/@jungchoi1/TIL-261013-%EC%B5%9C%EC%A2%85-project-%EB%AC%B4%EB%8F%84%EB%AC%B4%EC%97%87%EC%9D%84-%EB%8F%84%EC%99%80%EB%93%9C%EB%A6%B4%EA%B9%8C%EC%9A%94-%EB%AC%B4%EB%9F%AC%EB%B0%94%EB%9D%BC-%ED%8E%98%EB%A5%B4%EC%86%8C%EB%82%98-pr
- Published: Tue, 13 Oct 2026 01:36:51 GMT

<pre><code>[사용자 메시지 도착]
       │
       ▼
[1단계: 답변 생성 단계] ──▶ 여기서 if문으로 한쪽만 선택!
  ├── 사용자가 순수 인사(&quot;안녕&quot;)인 경우:
  │     └─▶ AI 모델 안 부르고 『ChatPersona.GREETING』 텍스트 선택
  │
  └── 질문이 섞인 경우(&quot;안녕 로밍 알려줘&quot;):
        └─▶ AI 모델을 호출하여 질문 답변 생성 (GREETING 사용 안 함)
       │
       ▼
[2단계: 최종 저장/반환 전 공통 후처리] - 추가됨(모든 메세지 생성 후처리로 추가)
  └── 무조건 『prependGreeting()』을 통과함
        ├── 1단계에서 GREETING을 썼다면? ──▶ if문에 걸려 그냥 통과 (추가 작업 X)
        └── AI 모델 답변이고 질문에 인사가 있었다면? ──▶ 앞에 &quot;안녕하세요! &quot;를 붙임
[3단계] 질문 처리 로직,,,</code></pre><h1 id="rulebase인사-자기소개등">RuleBase(인사, 자기소개등)</h1>
<ul>
<li>인사/감사등 + FAQ 확인 <code>Classifier</code>(인삿말등 제거해서 남으면 AI Base로 처리 이관)</li>
<li>인사/감사등 + FAQ의 경우 대답 제일 후처리로 (인삿말 추가<code>prependGreeting</code>+)FAQ</li>
<li>문맥관리에서 인사부분 제외(isPure()=true인경우 isSocial()=true로 이전 고려 할 대화에서 제외)</li>
<li>이모지만 보낸경우도 추가</li>
<li>되묻기의 경우 이런 질문과 무관한 대답의 경우 질문 완료로 DB Update방지<pre><code>[고객 메시지 도착]
     │
     ▼
1단계: &quot;이거 100% 순수 스몰톡인가?&quot; 검사 (classify)
     ├── ❌ 진짜 업무 질문이 섞여 있음 (&quot;로밍 신청 알려줘&quot;)
     │     └─▶ null 반환 ➔ 다음 상담 분석기(FAQ/LLM)로 토스!
     │
     └── ⭕ 100% 순수 스몰톡임 (&quot;안녕&quot;, &quot;고마워&quot;, &quot;너 누구야&quot;)
           │
           ▼
2단계: 대본집(Responder)에서 기본 답변 문구 가져오기
     └─▶ &quot;천만에요 😊 더 궁금한 점이 있으면 말씀해 주세요.&quot;
           │
           ▼
3단계: [가장 중요] &quot;혹시 아까 상담하던 도중이었나?&quot; 확인 (Context 확인)
     ├── ❌ 이전 상담 없음 ➔ 기본 답변 그대로 출력
     │
     └── ⭕ 아까 챗봇이 되묻기 질문을 던져놓고 대기 중이었음!
           └─▶ 기본 답변 뒤에 『아까 질문』을 다시 붙여줌!
               &quot;안녕하세요! 무러바라예요 😊
                앞서 안내드린 질문에도 답해 주시면 상담을 이어갈게요.&quot;
상황 1. 아무 상담도 없던 상태에서 인사할 때
고객: &quot;안녕&quot;
결과: &quot;안녕하세요! 무러바라예요 😊 무엇이 궁금하세요?&quot; (대본집 문구 그대로 나감)
상황 2. 되묻기 질문 대기 중에 고객이 딴청(인사) 피울 때
챗봇: &quot;어느 나라로 가시나요?&quot; (고객 답변 대기 중)
고객: &quot;바라야 안녕&quot; (뜬금없이 인사)
결과: &quot;안녕하세요! 무러바라예요 😊\n\n앞서 안내드린 질문에도 답해 주시면 상담을 이어갈게요.&quot;
👉 상담 상태를 깨뜨리지 않고 인사도 받아주면서 원래 하던 질문으로 자연스럽게 유도합니다!
상황 3. 진짜 업무 질문일 때
고객: &quot;로밍 신청 알려줘&quot;
결과: null 반환 ➔ 뒤에 대기 중인 RAG / FAQ 검색 파이프라인으로 넘겨서 답변을 생성하게 합니다.</code></pre><h1 id="멀티턴-시-인사말-배제">멀티턴 시 인사말 배제</h1>
</li>
<li>대화도중 인사/감사만 하는경우 진행중이던 대화가 끝나지 않음을 <code>persistBasicConversation()=true</code>추가해서 인사용 DB (finished)Update 예외처리 추가<h1 id="faq--인사감사">FAQ + 인사/감사</h1>
</li>
<li>'무러바라' 프로필 프롬프트 추가<h1 id="전처리">전처리</h1>
</li>
<li>(RuleBase와 AI로 넘기는 경우)사전에 이모지, 기호[], 기호: 특수처리 추가</li>
<li>되묻기 rule 조건추가</li>
<li>후속질문 판단, 되묻기 대기상태 판단, 문맥 복원여부 판단 적용</li>
</ul>
<hr />
<h2 id="커밋-내역">커밋 내역</h2>
<table>
<thead>
<tr>
<th>커밋</th>
<th>역할</th>
<th>예시 시나리오</th>
</tr>
</thead>
<tbody><tr>
<td><strong>① <code>9905e7e</code></strong></td>
<td><strong>인사와 실제 질문 구분</strong></td>
<td><code>바라야 😊 .5GB 요금제 있나요?</code> → 호칭·이모지는 정리하고 <strong><code>.5GB 요금제 있나요?</code>는 보존</strong>합니다.</td>
</tr>
<tr>
<td><strong>② <code>8fbd89b</code></strong></td>
<td><strong>FAQ 검색·답변에 적용</strong></td>
<td><code>안녕 바라야, 유심 비용 알려줘</code> → <strong>상담 본문으로 FAQ를 검색</strong>하고, 근거에 따라 무러바라의 친근한 존댓말로 답합니다.</td>
</tr>
<tr>
<td><strong>③ <code>44b3c5d</code></strong></td>
<td><strong>이전 상담과 질문 연결</strong></td>
<td>로밍 상담 후 <code>[문의] 무러바라님 그럼 필요한 서류는?</code> → <strong>이전 로밍 상담의 서류를 묻는 질문으로 연결 판단</strong>합니다.</td>
</tr>
<tr>
<td><strong>④ <code>531e3f1</code></strong></td>
<td><strong>기본 대화에 응답하면서 상담 상태 유지</strong></td>
<td>“어느 지역인가요?”라는 질문에 <code>고마워 바라야 😊</code> → 감사에 답하고 지역을 다시 안내합니다. <strong>대기 상태와 재질문 횟수는 유지</strong>합니다.</td>
</tr>
<tr>
<td><strong>⑤ <code>408bbfb</code></strong></td>
<td><strong>감사에 섞인 실제 조건 답변 처리</strong></td>
<td>지역 질문에 <code>강남역이요, 고마워 바라야 😊</code> → <strong>강남역을 지역 조건으로 저장</strong>합니다. <code>네, 고마워요</code>도 FAQ의 “예” 선택지로 처리합니다.</td>
</tr>
<tr>
<td><strong>⑥ <code>b1461c2</code></strong></td>
<td><strong>AI 지침 버전명을 DB에 저장 가능하게 수정</strong></td>
<td>30자 제한을 넘던 이름을 <strong>21자·19자</strong>로 줄입니다. 지침 내용은 같습니다.</td>
</tr>
</tbody></table>
