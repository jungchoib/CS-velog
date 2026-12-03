# tmp2

- Link: https://velog.io/@jungchoi1/tmp2
- Published: Wed, 30 Sep 2026 08:03:51 GMT

<h1 id="가까운-매장-검색-프론트-연동-안내-telme-68-→-t3">가까운 매장 검색 프론트 연동 안내 (TELME-68 → T3)</h1>
<p>내 위치에서 가까운 매장을 찾는 기능을 프론트에서 어떻게 호출하고, 무엇을 함께 정해야 하는지 정리한다.
검색 로직(TELME-68)은 구현됐고, <strong>HTTP API는 T3에서 연다.</strong> 아래 API 모양은 T3에서 확정할 초안이다. 이름·형식은 이 문서의 7절을 논의한 뒤 바뀔 수 있다.</p>
<h2 id="1-지금-상태">1. 지금 상태</h2>
<table>
<thead>
<tr>
<th>항목</th>
<th>상태</th>
</tr>
</thead>
<tbody><tr>
<td>좌표로 가까운 매장 찾기 (거리순, 거리 m)</td>
<td>구현 완료 (<code>StoreSearchService.findNearbyStores</code>)</td>
</tr>
<tr>
<td>업무 종류 필터 (여러 개 = 모두 가능한 매장)</td>
<td>구현 완료</td>
</tr>
<tr>
<td>영업 중 필터</td>
<td>구현했지만 <strong>꺼 둠</strong>. 켜기 전까지 요청하면 오류(<code>STORE400-4</code>)</td>
</tr>
<tr>
<td><code>GET /api/v1/stores/nearby</code></td>
<td><strong>미구현 (T3)</strong></td>
</tr>
<tr>
<td>매장 카드의 영업 상태·오늘 영업시간</td>
<td><strong>미구현 (T2)</strong></td>
</tr>
<tr>
<td>위치 권한이 없을 때 지역으로 찾기</td>
<td>사용 가능 (<code>GET /api/v1/stores/region</code>, TELME-74)</td>
</tr>
</tbody></table>
<h2 id="2-api-초안-get-apiv1storesnearby">2. API 초안: <code>GET /api/v1/stores/nearby</code></h2>
<table>
<thead>
<tr>
<th>파라미터</th>
<th>필수</th>
<th>형식</th>
<th>기본값</th>
<th>범위·규칙</th>
</tr>
</thead>
<tbody><tr>
<td><code>lat</code></td>
<td>필수</td>
<td>실수 (WGS84 위도)</td>
<td>-</td>
<td>-90 ~ 90</td>
</tr>
<tr>
<td><code>lng</code></td>
<td>필수</td>
<td>실수 (WGS84 경도)</td>
<td>-</td>
<td>-180 ~ 180</td>
</tr>
<tr>
<td><code>radius</code></td>
<td>선택</td>
<td>정수 (m)</td>
<td>10000</td>
<td>1 ~ 10000. 지도 화면은 현재 축척에 맞는 값을 보낸다(5절)</td>
</tr>
<tr>
<td><code>limit</code></td>
<td>선택</td>
<td>정수</td>
<td>5</td>
<td>1 ~ 20</td>
</tr>
<tr>
<td><code>serviceTypes</code></td>
<td>선택</td>
<td>업무 코드 여러 개 (<code>?serviceTypes=USIM_REISSUE&amp;serviceTypes=PORT_IN</code>)</td>
<td>없음</td>
<td><code>NEW_LINE</code>, <code>PORT_IN</code>, <code>NAME_CHANGE</code>, <code>USIM_REISSUE</code>. 여러 개면 <strong>모두 가능한</strong> 매장만</td>
</tr>
<tr>
<td><code>openNow</code></td>
<td>선택</td>
<td><code>true</code> / <code>false</code></td>
<td><code>false</code></td>
<td>지금은 <code>true</code>를 보내면 <code>STORE400-4</code>. 켜질 때까지 UI에서 숨긴다</td>
</tr>
</tbody></table>
<p>카카오 지도 SDK의 좌표(<code>LatLng</code>)는 WGS84 위경도라 변환 없이 그대로 보낸다. 위도·경도 순서가 바뀌지 않게 주의한다(한국 위도는 33<del>38, 경도는 124</del>132).</p>
<h2 id="3-응답">3. 응답</h2>
<p>공통 응답 형식(<code>isSuccess</code>, <code>code</code>, <code>message</code>, <code>result</code>)의 <code>result</code>가 매장 목록이다. 아래 값은 형식을 보여 주는 예시다.</p>
<pre><code class="language-json">{
  &quot;isSuccess&quot;: true,
  &quot;code&quot;: &quot;200&quot;,
  &quot;message&quot;: &quot;OK&quot;,
  &quot;result&quot;: [
    {
      &quot;storeId&quot;: 12,
      &quot;name&quot;: &quot;예시 매장&quot;,
      &quot;address&quot;: &quot;서울특별시 중구 세종대로 110&quot;,
      &quot;phone&quot;: &quot;02-000-0000&quot;,
      &quot;latitude&quot;: 37.566295,
      &quot;longitude&quot;: 126.977945,
      &quot;distanceMeters&quot;: 184
    }
  ]
}</code></pre>
<table>
<thead>
<tr>
<th>필드</th>
<th>설명</th>
</tr>
</thead>
<tbody><tr>
<td><code>distanceMeters</code></td>
<td>요청 좌표에서의 직선 거리, m 단위 정수(반올림). <code>1.2km</code> 같은 표시 형식은 프론트에서 정한다</td>
</tr>
<tr>
<td>순서</td>
<td>가까운 순. 거리가 같으면 <code>storeId</code> 작은 순이라 같은 요청이면 순서가 항상 같다. 프론트에서 다시 정렬하지 않아도 된다</td>
</tr>
</tbody></table>
<h2 id="4-알아-둘-동작">4. 알아 둘 동작</h2>
<ul>
<li><strong>필터가 없으면 반경을 보지 않는다.</strong> 업무 조건 없이 찾으면 반경과 관계없이 가장 가까운 매장 N곳이 나온다. 주변에 매장이 없으면 멀리 있는 매장이 나오고, 지도 화면 밖 매장이 섞일 수 있다(7절 논의)</li>
<li><strong>필터가 있으면 반경 안에서만</strong> 찾는다. 반경 안에 조건 맞는 매장이 없으면 빈 목록이다</li>
<li><strong>국내 서비스 지역 밖</strong>(해외 로밍 등, 위도 33.0<del>38.7 · 경도 124.5</del>132.0 밖)은 오류가 아니라 <strong>빈 목록</strong>이다</li>
<li>폐업·삭제 매장은 어떤 경우에도 나오지 않는다</li>
<li>응답은 수 ms 수준이다(전국 4만 곳 기준 로컬 측정 최악 약 4ms, <code>docs/STORE_NEAREST_SEARCH.md</code> 11절)</li>
</ul>
<h2 id="5-프론트에-요청하는-사용법">5. 프론트에 요청하는 사용법</h2>
<h3 id="51-지도-화면-반경은-현재-축척에서-계산해서-보낸다">5.1 지도 화면: 반경은 현재 축척에서 계산해서 보낸다</h3>
<p>반경을 보내지 않으면 10km로 찾아서, 지도를 확대해도 화면 밖 매장이 결과를 차지한다. 화면 중심에서 모서리까지의 거리를 반경으로 보내고 10km를 넘지 않게 한다.</p>
<pre><code class="language-js">// 예시: 카카오 지도 SDK
function currentRadiusMeters(map) {
  const center = map.getCenter();
  const northEast = map.getBounds().getNorthEast();
  const meters = new kakao.maps.Polyline({ path: [center, northEast] }).getLength();
  return Math.min(Math.max(Math.round(meters), 1), 10000);
}</code></pre>
<p>독립 페이지나 목록 화면처럼 축척이 없는 곳은 <code>radius</code>를 생략한다(10km).</p>
<h3 id="52-지도-이동-중에는-호출하지-않는다">5.2 지도 이동 중에는 호출하지 않는다</h3>
<p>드래그·확대 중에 이벤트마다 부르면 요청이 몰린다. 카카오 지도의 <code>idle</code> 이벤트(이동이 끝났을 때)에서 한 번만 부른다.</p>
<pre><code class="language-js">kakao.maps.event.addListener(map, 'idle', () =&gt; {
  const center = map.getCenter();
  searchNearby({ lat: center.getLat(), lng: center.getLng(), radius: currentRadiusMeters(map) });
});</code></pre>
<h3 id="53-빈-목록과-오류를-나눠서-보여-준다">5.3 빈 목록과 오류를 나눠서 보여 준다</h3>
<table>
<thead>
<tr>
<th>상황</th>
<th>응답</th>
<th>화면 제안</th>
</tr>
</thead>
<tbody><tr>
<td>주변에 매장 없음 · 서비스 지역 밖</td>
<td>200, 빈 목록</td>
<td>&quot;주변에 매장이 없어요&quot; + 지도 축소 또는 필터 해제 안내</td>
</tr>
<tr>
<td>위치 권한 거부 · 좌표를 못 얻음</td>
<td>요청하지 않는다</td>
<td>지역 선택 → <code>GET /api/v1/stores/region?region=법정동코드</code></td>
</tr>
<tr>
<td>검색 지연</td>
<td>503 <code>STORE503-0</code></td>
<td>&quot;잠시 후 다시 시도해 주세요&quot; (자동 재시도는 1회 정도)</td>
</tr>
<tr>
<td>입력 오류</td>
<td>400 (6절)</td>
<td>개발 중 확인용. 정상 UI 흐름에서는 나오지 않아야 한다</td>
</tr>
</tbody></table>
<h2 id="6-오류-코드">6. 오류 코드</h2>
<table>
<thead>
<tr>
<th>HTTP</th>
<th>코드</th>
<th>조건</th>
</tr>
</thead>
<tbody><tr>
<td>400</td>
<td><code>STORE400-0</code></td>
<td>좌표 없음, 숫자가 아님, 지구 좌표 범위 밖</td>
</tr>
<tr>
<td>400</td>
<td><code>STORE400-1</code></td>
<td><code>radius</code>가 1 미만 또는 10000 초과</td>
</tr>
<tr>
<td>400</td>
<td><code>STORE400-2</code></td>
<td><code>limit</code>이 1 미만 또는 20 초과</td>
</tr>
<tr>
<td>400</td>
<td><code>STORE400-3</code></td>
<td><code>serviceTypes</code>에 빈 값이 섞임</td>
</tr>
<tr>
<td>400</td>
<td><code>STORE400-4</code></td>
<td>영업 중 필터가 꺼져 있는데 <code>openNow=true</code></td>
</tr>
<tr>
<td>503</td>
<td><code>STORE503-0</code></td>
<td>검색 쿼리가 2초를 넘김</td>
</tr>
</tbody></table>
<p>업무 코드 자체가 잘못된 경우(예: <code>serviceTypes=ABC</code>)의 응답 코드는 T3에서 요청 바인딩 방식과 함께 정한다.</p>
<h2 id="7-함께-정할-것">7. 함께 정할 것</h2>
<table>
<thead>
<tr>
<th>#</th>
<th>항목</th>
<th>선택지</th>
<th>백엔드 제안</th>
</tr>
</thead>
<tbody><tr>
<td>1</td>
<td>파라미터 이름</td>
<td><code>lat</code>·<code>lng</code>·<code>radius</code> / <code>latitude</code>·<code>longitude</code>·<code>radiusMeters</code></td>
<td>T3 티켓대로 <code>lat</code>·<code>lng</code>·<code>radius</code>(m)</td>
</tr>
<tr>
<td>2</td>
<td>지도 화면에서 필터 없을 때 반경 적용</td>
<td>지금처럼 반경 무시(항상 N곳) / 지도 화면이면 반경 적용</td>
<td>지도 화면은 반경 적용이 자연스럽다. 필요하면 <code>radius</code>를 보낼 때만 적용하도록 T3에서 바꾼다</td>
</tr>
<tr>
<td>3</td>
<td>여러 업무를 골랐을 때</td>
<td>모두 가능(AND, 지금 구현) / 하나라도 가능(OR)</td>
<td>AND. 한 번 방문으로 끝나는 매장을 찾는 목적</td>
</tr>
<tr>
<td>4</td>
<td>지역 검색(<code>/region</code>, B파트)과 매장 카드 모양</td>
<td>지역 검색은 <code>serviceType</code> 1개·페이징·가능 업무 목록 포함, 가까운 매장은 <code>serviceTypes</code> 여러 개·페이징 없음·업무 목록 없음</td>
<td>두 API는 따로 쓰는 게 맞다(지역 검색은 위치 권한이 없을 때). 같은 매장 카드 컴포넌트를 쓴다면 카드 필드만 B파트·프론트와 맞춘다</td>
</tr>
<tr>
<td>5</td>
<td>더 보기(페이징)</td>
<td>없음(최대 20곳) / 페이징</td>
<td>가까운 매장은 20곳이면 충분하다고 보고 페이징 없음</td>
</tr>
<tr>
<td>6</td>
<td>매장 카드 필드</td>
<td>지금: 이름·주소·전화·좌표·거리</td>
<td>영업 상태·오늘 영업시간(T2), 가능 업무를 T3에서 추가할지 카드 디자인 기준으로 정한다</td>
</tr>
<tr>
<td>7</td>
<td>영업 중 토글 노출 시점</td>
<td>지금 숨김 / 켜질 때 노출</td>
<td>공휴일·임시 휴무 데이터가 준비돼 백엔드가 켤 때 알린다. 그 전에는 숨김</td>
</tr>
<tr>
<td>8</td>
<td>위치 권한 거부 흐름</td>
<td>지역 선택 화면 / 기본 좌표(예: 서울시청)</td>
<td>지역 선택(<code>/region</code>). 임의 좌표는 사용자를 헷갈리게 한다</td>
</tr>
<tr>
<td>9</td>
<td>첫 화면 좌표</td>
<td>현재 위치 / 마지막으로 본 지도 위치</td>
<td>프론트 결정</td>
</tr>
</tbody></table>
