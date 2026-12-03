# [TIL - 261002] (최종 project) 무도(무엇을 도와드릴까요) - 외부(kakaoMap)API 연동

- Link: https://velog.io/@jungchoi1/TIL-261002-%EC%B5%9C%EC%A2%85-project-%EB%AC%B4%EB%8F%84%EB%AC%B4%EC%97%87%EC%9D%84-%EB%8F%84%EC%99%80%EB%93%9C%EB%A6%B4%EA%B9%8C%EC%9A%94-%EC%99%B8%EB%B6%80kakaoMapAPI-%EC%97%B0%EB%8F%99
- Published: Fri, 02 Oct 2026 08:40:23 GMT

<h1 id="restclient">RestClient</h1>
<ul>
<li>외부 api호출 위한 객체<h2 id="simpleclienthttprequestfactory">SimpleClientHttpRequestFactory</h2>
</li>
<li>특정 Http연결을 위한 객체 생성기</li>
<li>setConnectTimeout(연결ACK까지), setReadTimeout(Req대한 Resp까지)</li>
</ul>
<hr />
<h1 id="외부-api-호출-시나리오">외부 API 호출 시나리오</h1>
<h3 id="외부-호출-api종류순서locationlookupresulttype">외부 호출 API종류.순서(LocationLookupResult.Type)</h3>
<ol>
<li>/v2/local/search/address.{포멧}: 위치<ul>
<li>ex) 송파구 잠실동 - <strong>REGION</strong>(bCode) -&gt; 코드기반 검색</li>
<li>ex2) 올림픽로 300 - <strong>ADDRESS</strong>(구체적인 지점1곳) -&gt; 거리기반 검색</li>
</ul>
</li>
<li>v2/local/search/keyword.{포멧}: 키워드<ul>
<li>ex) 잠실역 - <strong>PLACE</strong>(위도/경도만) -&gt; 1st결과 선택, 거리기반 검색</li>
</ul>
</li>
</ol>
