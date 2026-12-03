# [TIL - 261006] (최종 project) 무도(무엇을 도와드릴까요) - 매장 시나리오 조립

- Link: https://velog.io/@jungchoi1/TIL-261006-%EC%B5%9C%EC%A2%85-project-%EB%AC%B4%EB%8F%84%EB%AC%B4%EC%97%87%EC%9D%84-%EB%8F%84%EC%99%80%EB%93%9C%EB%A6%B4%EA%B9%8C%EC%9A%94-%EB%A7%A4%EC%9E%A5-%EC%8B%9C%EB%82%98%EB%A6%AC%EC%98%A4-%EC%A1%B0%EB%A6%BD
- Published: Tue, 06 Oct 2026 06:29:31 GMT

<ul>
<li>Adapter의 경우 기존 대응상황이 2가지인데 코드는 1가지만 처리하게 하고, 다른방식으로 처리를 추가하기 위해 해당 방식의 처리가 적용되지 않은경우에 사용</li>
<li>사용예시<pre><code>상황: 챗봇이 &quot;어느 동네 매장을 찾으시나요?&quot;라고 물어봤습니다. (location을 기다리는 중)
</code></pre></li>
</ul>
<p>사용자 행동: 텍스트로 &quot;강남역&quot;이라고 안 치고, 스마트폰의 '현재 위치 전송(GPS)' 버튼만 눌렀습니다.</p>
<p>AI의 멍청한 판단: 사용자가 '글자'를 안 보냈으니, AI는 &quot;사용자가 지역(location)에 대한 대답을 안 했네! (!resolution.answersWaitingField())&quot; 라고 분석 결과를 내놓습니다.</p>
<p>어댑터의 가로채기 및 수정: AI가 &quot;대답 안 했다&quot;고 했지만 무시하고, 강제로 &quot;좌표로 대답했다&quot;고 상태를 업데이트(수정)해서 다음 단계로 넘겨주는 것입니다.</p>
<pre><code>---
#### Card
- 하나의 덩어리로 묶인 UI 요소를 지칭
---
#### 새로운 메타데이터 추가 전략
- 기존 텍스트 칼럼에 합치기
  - 안내문구 | 메타데이터 형태로 우겨넣음 ➔ 프론트엔드가 파싱해야 하는 지옥이 열림 (Anti-pattern)
- 테이블 쪼개기 (다형성)
  - 일반 채팅용, 매장 검색용 테이블을 분리 ➔ 채팅 히스토리 조회 시 복잡한 Join이 발생해 성능 저하
- 단일 테이블 + Nullable 칼럼(확장성 + 성능)
  - ChatMessage 테이블에 메타데이터 전용 칼럼을 추가하고, 안 쓸 땐 null로 둠
  - 단 생성자 오버로딩 등 기존 작업한것도 사용할수 있게 확장만 하기
---
### 지도 시나리오
- (입력받은)지역O(지역코드/지역좌표) / 지역X+GPS O/ 둘다 없으면 되묻기 채팅에선 코드기반 / 좌표기반 같은 카드(UI)로 표현(코드기반-distanceMeter=Null)
- SSE complete는 DB에 채팅 내역 저장 후 날림
#### 추가된 column
storeSearchContext
```java
{&quot;type&quot;: &quot;REGION&quot;, &quot;PLACE&quot;, &quot;CURRENT_LOCATION”
  &quot;label&quot;: &quot;강남구&quot;, “강남역”, “현재위치&quot;
  &quot;radiusMeters&quot;: null, 1000, 1000}</code></pre><h4 id="칼럼추가-시-변경방식-선정-이유">칼럼추가 시 변경방식 선정 이유</h4>
<ul>
<li>PurposeRoutingAnswerProvider에서 매장찾기null의 경우도 만든이유<ul>
<li>매장찾기(무거운 DB구축까지 필수)를 제외하고 가벼운 테스트, DB죽어도 일반답변으로 커버치기 가능하려고</li>
</ul>
</li>
<li>추가된 칼럼을 포함한 wrapping / 기존 칼럼에 내용을 추가하여 칼럼을 수정하는 방식 은 버려짐<h4 id="요청-msg">요청 Msg</h4>
</li>
<li>우림님은 좌표가 없을때(지역O[지역코드], 둘다 없어서 되묻기 할때?) 사용할 NamedLocationStoreSearchPort 구현?</li>
<li>프론트는 실시간 통신(SSE) 쪽 로직은 변경하실 필요 없고, 프론트에서 기존에 채팅 이력을 불러오거나 새 메시지 내용을 그릴 때 호출하시는 ChatSessionService.getMessages (이력 조회 API)의 응답값에 해당 필드가 추가되었습니다.
따라서 프론트엔드에서는 해당 API 처리 부분만 수정해서, 응답으로 넘어오는 storeSearchContext로 매장 카드 목록 위에 검색 기준 제목을 추가로 보여주시면 될것같아요</li>
</ul>
