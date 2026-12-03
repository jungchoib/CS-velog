# [TIL - 261019] (최종 project) 무도(무엇을 도와드릴까요) - 베타테스트

- Link: https://velog.io/@jungchoi1/TIL-261019-%EC%B5%9C%EC%A2%85-project-%EB%AC%B4%EB%8F%84%EB%AC%B4%EC%97%87%EC%9D%84-%EB%8F%84%EC%99%80%EB%93%9C%EB%A6%B4%EA%B9%8C%EC%9A%94-%EB%B2%A0%ED%83%80%ED%85%8C%EC%8A%A4%ED%8A%B8
- Published: Mon, 19 Oct 2026 05:46:10 GMT

<h1 id="베타-테스트">베타 테스트</h1>
<ul>
<li>Back의 단위테스트와 달리, Front에 log수집을 붙여 User가 겪는 상황 및 에러 기록</li>
<li>현재는 로컬(front)에만 사용기록? 수집 추가<h2 id="clarity사람이-누른곳">Clarity(사람이 누른곳)</h2>
</li>
<li><strong>화면녹화</strong>, <strong>히트맵</strong>(클릭횟수 많은곳 표기)</li>
<li>민감정보(채팅내용등)마스킹 화면 제공<ul>
<li>하지만 Clarity 서버에 전달되는것도 마스킹이 되는지는 아직 모름<h2 id="sentry오류난-곳">Sentry(오류난 곳)</h2>
</li>
</ul>
</li>
<li>화면에서 난 <strong>오류기록</strong>(back도 front도 놓친 에러)</li>
<li>front에서 try-catch로 back의 오류를 처리해버리면 Sentry엔 안담김<ul>
<li><code>Sentry.captureException()</code>로 해결?</li>
</ul>
</li>
<li>back의 로그처럼 front도 client에만 남기지 않고 DB로 로그 기록할 수 있지만 너무 무거워서 Sentry로 선택적으로 기록한다<h2 id="gagoogle-analytics성공-횟수">GA(Google Analytics)[성공 횟수]</h2>
</li>
<li>비즈니스 로직단위로 프론트의 요청을 구분하여(여러 API를 포함할 수 있다.)이벤트 마다 Google에 저장한다.</li>
<li>중복 count를 주의해야한다.</li>
</ul>
<hr />
<h1 id="local-toolsdocker">Local Tools(Docker)</h1>
<h2 id="posthoglocal-ga">PostHog(local GA)</h2>
<ul>
<li>로컬서버에서 돌리는 (Clarity + GA)느낌: GA대체 가능</li>
<li>마스킹은 여전히 필요<h2 id="elastic-searchkibana">Elastic Search(+Kibana)</h2>
</li>
<li>백엔드 텍스트(log) 검색 엔진</li>
<li>requestId로 성능 Up<h2 id="playwrightci">Playwright(CI)</h2>
</li>
<li>(웹 조작)스크립트로 E2E 테스트 자동화<ul>
<li>웹+서버+DB까지 전부 확인하는 E2E(최종)테스트</li>
</ul>
</li>
</ul>
<hr />
<h1 id="오늘의-논의-사항">오늘의 논의 사항</h1>
<ul>
<li>AWS에서 엑사원을 돌리기 위한 GPU사용을 위한 인스턴스는 너무 비쌈 -&gt; 배드락 리젼을 백업으로 두는게 낫지 않는지 / 장애시에만 GPU 인스턴스를 켜고.끄기</li>
</ul>
