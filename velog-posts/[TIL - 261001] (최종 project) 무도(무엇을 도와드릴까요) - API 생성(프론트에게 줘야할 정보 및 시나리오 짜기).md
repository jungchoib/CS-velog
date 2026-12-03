# [TIL - 261001] (최종 project) 무도(무엇을 도와드릴까요) - API 생성(프론트에게 줘야할 정보 및 시나리오 짜기)

- Link: https://velog.io/@jungchoi1/TIL-261001-%EC%B5%9C%EC%A2%85-project-%EB%AC%B4%EB%8F%84%EB%AC%B4%EC%97%87%EC%9D%84-%EB%8F%84%EC%99%80%EB%93%9C%EB%A6%B4%EA%B9%8C%EC%9A%94-API-%EC%83%9D%EC%84%B1%ED%94%84%EB%A1%A0%ED%8A%B8%EC%97%90%EA%B2%8C-%EC%A4%98%EC%95%BC%ED%95%A0-%EC%A0%95%EB%B3%B4-%EB%B0%8F-%EC%8B%9C%EB%82%98%EB%A6%AC%EC%98%A4-%EC%A7%9C%EA%B8%B0
- Published: Thu, 01 Oct 2026 13:34:29 GMT

<h1 id="사용자-매장-조회-api">사용자 매장 조회 API</h1>
<p>가까운 매장 찾기, 지도 화면, 매장 상세에서 쓰는 API입니다. 지역으로 찾기(<code>GET /api/v1/stores/region</code>)는 B파트 문서를 따릅니다. 세 API 모두 로그인 없이 호출할 수 있습니다.</p>
<p>모든 응답은 공통 응답 형식(<code>isSuccess</code>, <code>code</code>, <code>message</code>, <code>result</code>)으로 감싸져 있습니다. 아래 예시는 <code>result</code> 안의 내용만 적었습니다. 예시 매장은 개발용 시드 데이터입니다.</p>
<h2 id="가까운-매장-검색">가까운 매장 검색</h2>
<p><code>GET /api/v1/stores/nearby</code>는 좌표에서 가까운 순으로 영업 중(폐점 제외) 매장을 반환합니다. 가까운 매장 목록과 지도 화면이 같은 API를 씁니다. 지도 화면은 <code>radiusMeters</code>에 화면 반경을 넣어 호출합니다.</p>
<pre><code>GET /api/v1/stores/nearby?latitude=37.4979&amp;longitude=127.0276&amp;radiusMeters=3000&amp;limit=5&amp;serviceTypes=USIM_REISSUE&amp;serviceTypes=PORT_IN</code></pre><table>
<thead>
<tr>
<th>파라미터</th>
<th>규칙</th>
</tr>
</thead>
<tbody><tr>
<td><code>latitude</code></td>
<td>필수. 위도 -90~90</td>
</tr>
<tr>
<td><code>longitude</code></td>
<td>필수. 경도 -180~180</td>
</tr>
<tr>
<td><code>radiusMeters</code></td>
<td>선택. 검색 반경(m). 기본 10000. 10000보다 크게 보내면 10000으로 줄여서 검색하고, 실제 적용한 값을 응답의 <code>radiusMeters</code>로 돌려줍니다. 1보다 작으면 오류</td>
</tr>
<tr>
<td><code>limit</code></td>
<td>선택. 최대 몇 곳을 받을지. 기본 5, 1~20</td>
</tr>
<tr>
<td><code>serviceTypes</code></td>
<td>선택. 업무 코드. 여러 개를 보내려면 파라미터를 반복합니다. 여러 개면 <strong>모두 가능한</strong> 매장만 반환합니다. 값 없이 보내면(<code>serviceTypes=</code>) 업무 조건 없이 검색합니다</td>
</tr>
<tr>
<td><code>openNow</code></td>
<td>보내지 않습니다. 영업 중 필터는 아직 지원하지 않아 <code>true</code>를 보내면 오류입니다</td>
</tr>
</tbody></table>
<p>업무 코드는 <code>GET /api/v1/stores/service-types</code>에서 받은 <code>code</code>를 그대로 씁니다.</p>
<pre><code class="language-json">{
  &quot;stores&quot;: [
    {
      &quot;storeId&quot;: 114,
      &quot;name&quot;: &quot;텔미 강남구4호점&quot;,
      &quot;address&quot;: &quot;서울특별시 강남구 강남대로118길 46&quot;,
      &quot;phone&quot;: null,
      &quot;latitude&quot;: 37.507231,
      &quot;longitude&quot;: 127.026918,
      &quot;distanceMeters&quot;: 1038
    }
  ],
  &quot;radiusMeters&quot;: 3000
}</code></pre>
<table>
<thead>
<tr>
<th>필드</th>
<th>설명</th>
</tr>
</thead>
<tbody><tr>
<td><code>stores</code></td>
<td>가까운 순. 같은 거리면 <code>storeId</code> 순</td>
</tr>
<tr>
<td><code>distanceMeters</code></td>
<td>요청 좌표에서 매장까지의 <strong>직선거리</strong>(m, 정수). 실제 이동 거리와 다릅니다. 1km 이상을 km로 바꾸는 표시는 화면에서 처리합니다</td>
</tr>
<tr>
<td><code>phone</code></td>
<td>없을 수 있습니다(<code>null</code>). 없으면 전화하기 버튼을 숨겨 주세요</td>
</tr>
<tr>
<td><code>radiusMeters</code></td>
<td>실제로 검색한 반경. 요청보다 작을 수 있습니다</td>
</tr>
</tbody></table>
<p>결과가 없어도 성공 응답이며 <code>stores</code>가 빈 배열입니다. 반경 안에 매장이 없거나, 업무 조건을 모두 만족하는 매장이 없거나, 좌표가 국내 서비스 지역 밖일 때입니다.</p>
<p>지도 화면에서 알아 둘 점:</p>
<ul>
<li>한 번에 최대 20곳만 받습니다. <code>limit</code>을 보내지 않으면 5곳이므로 지도에서는 <code>limit=20</code>으로 요청해 주세요. 지도를 많이 축소해도 지도 중심에서 가까운 20곳만 표시되고 그 밖의 매장은 보이지 않습니다.</li>
<li>반경은 최대 10km입니다. 화면이 그보다 넓어도 지도 중심에서 10km 안의 매장만 반환합니다.</li>
<li>마커 묶어 보기는 서버에서 하지 않습니다. 받은 매장을 카카오 지도 <code>MarkerClusterer</code>로 묶어 주세요. 묶는 축척과 간격은 화면에서 정합니다.</li>
</ul>
<h2 id="매장-상세">매장 상세</h2>
<p><code>GET /api/v1/stores/{storeId}</code>는 매장 하나의 정보를 반환합니다. 폐점한 매장은 404입니다.</p>
<pre><code class="language-json">{
  &quot;storeId&quot;: 101,
  &quot;name&quot;: &quot;텔미 강남구1호점&quot;,
  &quot;address&quot;: &quot;서울특별시 강남구 도산대로15길 49&quot;,
  &quot;phone&quot;: null,
  &quot;latitude&quot;: 37.521450,
  &quot;longitude&quot;: 127.023326,
  &quot;hours&quot;: [
    { &quot;dayOfWeek&quot;: &quot;MONDAY&quot;, &quot;openTime&quot;: &quot;10:00:00&quot;, &quot;closeTime&quot;: &quot;19:00:00&quot;, &quot;closed&quot;: false },
    { &quot;dayOfWeek&quot;: &quot;SATURDAY&quot;, &quot;openTime&quot;: &quot;10:00:00&quot;, &quot;closeTime&quot;: &quot;17:00:00&quot;, &quot;closed&quot;: false },
    { &quot;dayOfWeek&quot;: &quot;SUNDAY&quot;, &quot;openTime&quot;: null, &quot;closeTime&quot;: null, &quot;closed&quot;: true }
  ],
  &quot;services&quot;: [
    { &quot;code&quot;: &quot;NEW_LINE&quot;, &quot;name&quot;: &quot;신규가입&quot; },
    { &quot;code&quot;: &quot;PORT_IN&quot;, &quot;name&quot;: &quot;번호이동&quot; },
    { &quot;code&quot;: &quot;NAME_CHANGE&quot;, &quot;name&quot;: &quot;명의변경&quot; },
    { &quot;code&quot;: &quot;USIM_REISSUE&quot;, &quot;name&quot;: &quot;유심재발급&quot; }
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
<td><code>hours</code></td>
<td>월요일부터 순서대로. 위 예시는 화~금을 생략했습니다. 휴무일은 <code>closed: true</code>이고 시간이 <code>null</code>입니다. 등록되지 않은 요일은 배열에 없으니 &quot;정보 없음&quot;으로 표시해 주세요</td>
</tr>
<tr>
<td><code>hours[].dayOfWeek</code></td>
<td><code>MONDAY</code> ~ <code>SUNDAY</code></td>
</tr>
<tr>
<td><code>services</code></td>
<td>가능한 업무. 항상 같은 순서로 옵니다</td>
</tr>
</tbody></table>
<p>현재 영업 상태(영업 중, 영업 종료, 오늘 휴무)는 영업 상태 판정 작업 이후 <code>businessStatus</code> 필드로 추가할 예정입니다. 그 전까지 화면에서 영업 상태를 표시하지 않습니다.</p>
<h2 id="업무-종류-목록">업무 종류 목록</h2>
<p><code>GET /api/v1/stores/service-types</code>는 업무 선택 칩에 쓸 목록을 반환합니다. 파라미터는 없습니다.</p>
<pre><code class="language-json">{
  &quot;serviceTypes&quot;: [
    { &quot;code&quot;: &quot;NEW_LINE&quot;, &quot;name&quot;: &quot;신규가입&quot; },
    { &quot;code&quot;: &quot;PORT_IN&quot;, &quot;name&quot;: &quot;번호이동&quot; },
    { &quot;code&quot;: &quot;NAME_CHANGE&quot;, &quot;name&quot;: &quot;명의변경&quot; },
    { &quot;code&quot;: &quot;USIM_REISSUE&quot;, &quot;name&quot;: &quot;유심재발급&quot; }
  ]
}</code></pre>
<p>칩에는 <code>name</code>을 표시하고, 검색 요청에는 <code>code</code>를 보냅니다.</p>
<h2 id="오류-응답">오류 응답</h2>
<table>
<thead>
<tr>
<th>HTTP</th>
<th>코드</th>
<th>API</th>
<th>조건</th>
</tr>
</thead>
<tbody><tr>
<td>400</td>
<td><code>STORE400-0</code></td>
<td>가까운 매장</td>
<td><code>latitude</code>·<code>longitude</code>가 없거나 범위 밖</td>
</tr>
<tr>
<td>400</td>
<td><code>STORE400-1</code></td>
<td>가까운 매장</td>
<td><code>radiusMeters</code>가 1보다 작음</td>
</tr>
<tr>
<td>400</td>
<td><code>STORE400-2</code></td>
<td>가까운 매장</td>
<td><code>limit</code>가 1~20 밖</td>
</tr>
<tr>
<td>400</td>
<td><code>STORE400-4</code></td>
<td>가까운 매장</td>
<td><code>openNow=true</code> (아직 지원하지 않음)</td>
</tr>
<tr>
<td>400</td>
<td><code>COMMON400-1</code></td>
<td>전체</td>
<td>숫자 자리에 숫자가 아닌 값, 없는 업무 코드, <code>storeId</code> 형식 오류. <code>result</code>에 잘못된 파라미터 이름과 &quot;요청 값의 형식이 올바르지 않습니다.&quot;가 담깁니다</td>
</tr>
<tr>
<td>404</td>
<td><code>STORE404-0</code></td>
<td>매장 상세</td>
<td>매장이 없거나 폐점함</td>
</tr>
<tr>
<td>503</td>
<td><code>STORE503-0</code></td>
<td>가까운 매장</td>
<td>검색이 지연됨. 잠시 후 다시 시도</td>
</tr>
</tbody></table>
<hr />
<h1 id="지도-시나리오">지도 시나리오</h1>
<pre><code>진입 (가까운 매장 찾기 버튼)
  └ 위치 권한 요청
    허용 → 가까운 매장 찾기 (현재 좌표로 조회)
    거부 → 지역으로 찾기 (B파트)

가까운 매장 찾기  /stores                        GET /api/v1/stores/nearby
  ├ 목록 = 가까운 순 5곳, 카드에 거리 표시 (m, 1km 이상은 km)  ← 직선거리
  ├ [업무 선택] 칩 여러 개 → 모두 가능한 매장만     serviceTypes
  │   └ 칩 목록                                    GET /api/v1/stores/service-types
  ├ [영업 중만] 토글 → 지금은 숨김 (T2 이후 노출)    openNow
  ├ [지도로 보기] → /stores/map
  ├ 카드 클릭 → /stores/{storeId}
  └ 결과 0건 → &quot;주변에 매장이 없어요&quot; + 업무 선택 해제 안내

지도 화면  /stores/map                          GET /api/v1/stores/nearby (radius = 화면 반경, 최대 10km)
  ├ 지도를 움직이면 [이 지역에서 다시 검색] 버튼 → 눌러야 조회 (프론트 제안)
  ├ 최대 20곳, 지도 중심에서 10km 안만 표시
  ├ 마커 클릭 → 매장 카드 → /stores/{storeId}
  └ 축소하면 가까운 매장끼리 묶어 보기 (추가기능)
      └ 받은 매장을 프론트 MarkerClusterer로 묶음 (서버 API 없음)
      └ 묶음 클릭 → 그 위치로 확대

지역으로 찾기  /stores/region  (B파트)            GET /api/v1/stores/region
  └ 시도 → 시군구 선택 → 목록 (페이지당 20곳)

매장 상세  /stores/{storeId}                    GET /api/v1/stores/{storeId}
  ├ 주소 · 전화 · 영업시간 7일 · 가능 업무 · 영업 상태 (T2 이후)
  ├ 폐점 매장 → 404 → &quot;없는 매장이에요&quot; 안내
  ├ [전화하기] → 전화 연결 (전화번호 없으면 버튼 숨김)
  └ [길찾기] → 카카오맵 길찾기로 이동 (추가기능)  ← 서버 API 없음, 링크만

채팅 매장 안내  /chat
  └ &quot;근처 유심 재발급 되는 매장&quot; 질문
    좌표 있음 → 가까운 매장 카드 (A파트)
    좌표 없음 → 지역·장소로 찾기 → 못 찾으면 되묻기 (B파트)
    카드 클릭 → /stores/{storeId}</code></pre>
