# tmp

- Link: https://velog.io/@jungchoi1/tmp
- Published: Wed, 30 Sep 2026 04:07:42 GMT

<h1 id="최근접-매장-검색-운영·확장-가이드-telme-68">최근접 매장 검색 운영·확장 가이드 (TELME-68)</h1>
<p>최근접 매장 검색을 RDS에 올리거나 조건을 더할 때 무엇을 해야 하는지 정리한다. 왜 이렇게 설계했는지는 <code>docs/STORE_NEAREST_SEARCH.md</code>(특히 11절)에 있다.</p>
<p>현재 구조를 한 줄로 요약하면 다음과 같다.</p>
<table>
<thead>
<tr>
<th>요청</th>
<th>경로</th>
<th>인덱스</th>
</tr>
</thead>
<tbody><tr>
<td>필터 없음</td>
<td><code>StoreNearbyQueryRepository.findNearest</code> (반경 없는 KNN)</td>
<td><code>idx_stores_geog_open</code> (V15)</td>
</tr>
<tr>
<td>정적 조건만 (업무 종류 등)</td>
<td><code>findNearestMatching</code> (태그 인덱스 KNN → 반경)</td>
<td><code>idx_stores_geog_tags</code> (V16)</td>
</tr>
<tr>
<td>동적 조건 섞임 (영업 중)</td>
<td><code>findNearestCandidatesMatching</code> → 모자라면 <code>findMatchingWithinRadius</code></td>
<td>위 두 인덱스 + <code>store_hours</code> 기본키</td>
</tr>
</tbody></table>
<p>동적 조건(영업 중)은 구현돼 있지만 <code>store.search.open-now-filter-enabled=false</code>로 꺼져 있다(3절).</p>
<h2 id="1-rds에-적용하기-전-확장-설치-마스터-계정">1. RDS에 적용하기 전: 확장 설치 (마스터 계정)</h2>
<p>V15가 <code>postgis</code>, V16이 <code>intarray</code> 확장을 만든다. 앱(Flyway) 계정에는 확장 생성 권한이 없을 수 있어서, <strong>마스터 계정으로 먼저 설치</strong>한다. 두 마이그레이션 모두 <code>CREATE EXTENSION IF NOT EXISTS</code>라 미리 설치돼 있으면 그대로 지나간다.</p>
<pre><code class="language-sql">-- 마스터 계정으로, 앱이 쓰는 DB에 접속해서 실행
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS intarray;

-- 확인: 두 줄이 나와야 한다
SELECT extname, extversion FROM pg_extension WHERE extname IN ('postgis', 'intarray');
SELECT postgis_full_version();</code></pre>
<ul>
<li>순서: 확장 설치 → 앱 배포(기동 시 Flyway가 V15, V16 적용)</li>
<li>설치를 빼먹으면 앱 기동 중 Flyway가 V15(또는 V16)에서 <code>permission denied to create extension</code> 으로 실패하고 앱이 뜨지 않는다</li>
<li>확장은 앱 계정의 <code>search_path</code>에 있는 스키마(기본 <code>public</code>)에 설치돼야 한다. 다른 스키마에 설치했다면 앱 계정의 <code>search_path</code>에 그 스키마를 넣는다</li>
<li><code>intarray</code>는 PostgreSQL 기본 배포(contrib)에 들어 있어 별도 패키지가 필요 없다. 로컬(<code>docker/postgres/Dockerfile</code>)과 CI는 이미 준비돼 있다</li>
<li><code>intarray</code>를 설치하면 <code>int[]</code>의 <code>@&gt;</code>, <code>&amp;&amp;</code> 같은 연산자가 intarray 쪽 연산자로 바뀐다. 현재 저장소에서 <code>int[]</code>에 이 연산자를 쓰는 곳은 매장 태그뿐이다. 나중에 <code>int[]</code> 컬럼에 GIN 인덱스(<code>array_ops</code>)를 만들면 인덱스를 못 쓸 수 있으니 그때 이 점을 확인한다</li>
<li>로컬(PostGIS 이미지)은 앱 계정이 슈퍼유저라 따로 할 일이 없다</li>
</ul>
<h2 id="2-정적-조건-추가하기-예-주차-가능-외국어-상담">2. 정적 조건 추가하기 (예: &quot;주차 가능&quot;, &quot;외국어 상담&quot;)</h2>
<p>정적 조건은 매장 태그 배열(<code>stores.tags int[]</code>)의 번호 하나다. 조건을 더해도 <strong>인덱스(<code>idx_stores_geog_tags</code>)는 바꾸지 않는다.</strong> 조건 종류가 늘어도 인덱스 하나로 버티는 것은 가상 속성 30종·동시 10개 선택까지 실측했다(<code>STORE_NEAREST_SEARCH.md</code> 11.3).</p>
<h3 id="21-바꿀-것-한눈에">2.1 바꿀 것 한눈에</h3>
<table>
<thead>
<tr>
<th>층</th>
<th>파일 / 객체</th>
<th>할 일</th>
</tr>
</thead>
<tbody><tr>
<td>DB 원천</td>
<td>새 테이블 (예: <code>store_attributes(store_id, code)</code>)</td>
<td>조건의 원천 데이터를 둔다. <code>store_id</code> 컬럼이 있어야 2.2의 트리거를 그대로 쓸 수 있다</td>
</tr>
<tr>
<td>DB 함수</td>
<td><code>store_tags(BIGINT)</code> (V16)</td>
<td>새 마이그레이션에서 <code>CREATE OR REPLACE FUNCTION</code>으로 원천 테이블을 <code>UNION ALL</code>하고 새 태그 번호로 바꾼다</td>
</tr>
<tr>
<td>DB 트리거</td>
<td><code>sync_store_tags()</code> (V16)</td>
<td>함수는 그대로 쓰고, 새 원천 테이블에 같은 트리거를 하나 더 건다</td>
</tr>
<tr>
<td>DB 데이터</td>
<td><code>stores.tags</code></td>
<td>새 마이그레이션 끝에서 기존 매장 태그를 다시 계산한다</td>
</tr>
<tr>
<td>Java 태그</td>
<td><code>store/repository/StoreTag.java</code></td>
<td>새 상수와 번호를 더한다(예: <code>PARKING(101)</code>). 이미 쓴 번호는 절대 바꾸지 않는다</td>
</tr>
<tr>
<td>Java 요청</td>
<td><code>store/dto/req/StoreNearbySearchRequest.java</code></td>
<td>새 조건을 받을 필드를 더한다(예: <code>Set&lt;StoreAttribute.Code&gt; attributes</code>)</td>
</tr>
<tr>
<td>Java 서비스</td>
<td><code>store/service/StoreSearchService.toConditions()</code></td>
<td>새 필드를 <code>StoreTag</code>로 바꿔 업무 종류 태그와 <strong>한 목록으로 합친 뒤</strong> <code>StoreTagCondition.of(...)</code>를 한 번만 만든다. null 원소 검증도 업무 종류처럼 한다</td>
</tr>
<tr>
<td>Java 오류</td>
<td><code>store/exception/StoreErrorCode.java</code></td>
<td>입력 검증 오류가 필요하면 다음 번호(<code>STORE400-5</code>)를 더한다</td>
</tr>
<tr>
<td>테스트</td>
<td><code>StoreTagConditionTest</code>, <code>StoreNearbyQueryRepositoryDatabaseTest</code>, <code>StoreSearchServiceTest</code></td>
<td>번호 중복, 트리거 동기화(<code>트리거가_태그를_맞춘다</code> 참고), Java·DB 번호 일치(<code>태그_번호는_Java와_DB가_같다</code> 참고), 요청 → 조건 변환</td>
</tr>
<tr>
<td>관리자</td>
<td>관리자 매장 API (TELME-71 계열)</td>
<td>원천 테이블 입력·수정 화면과 API는 관리자 파트와 맞춘다</td>
</tr>
</tbody></table>
<p><code>StoreNearbyQueryRepository</code>, <code>StoreTagCondition</code>, 인덱스는 바꾸지 않는다.</p>
<h3 id="22-마이그레이션-예시">2.2 마이그레이션 예시</h3>
<p>번호는 <code>docs/flyway.md</code> 1절의 명령으로 직접 센다.</p>
<pre><code class="language-sql">-- V{다음}__add_store_attributes.sql
CREATE TABLE store_attributes (
    store_id BIGINT      NOT NULL REFERENCES stores (store_id) ON DELETE CASCADE,
    code     VARCHAR(40) NOT NULL,          -- PARKING / FOREIGN_LANGUAGE ...
    PRIMARY KEY (store_id, code)
);

-- 태그 번호는 StoreTag(Java)와 같아야 한다. 업무 종류는 1~4, 매장 속성은 101부터 쓴다
CREATE OR REPLACE FUNCTION store_tags(target_store_id BIGINT) RETURNS INT[]
    LANGUAGE sql STABLE AS
$$
SELECT COALESCE(array_agg(DISTINCT t.tag ORDER BY t.tag), '{}')
FROM (SELECT CASE sst.code
                 WHEN 'NEW_LINE' THEN 1
                 WHEN 'PORT_IN' THEN 2
                 WHEN 'NAME_CHANGE' THEN 3
                 WHEN 'USIM_REISSUE' THEN 4
                 END AS tag
      FROM store_services ss
      JOIN store_service_types sst ON sst.service_type_id = ss.service_type_id
      WHERE ss.store_id = target_store_id
      UNION ALL
      SELECT CASE sa.code
                 WHEN 'PARKING' THEN 101
                 WHEN 'FOREIGN_LANGUAGE' THEN 102
                 END
      FROM store_attributes sa
      WHERE sa.store_id = target_store_id) t
WHERE t.tag IS NOT NULL
$$;

CREATE TRIGGER trg_store_attributes_tags
    AFTER INSERT OR UPDATE OR DELETE ON store_attributes
    FOR EACH ROW
EXECUTE FUNCTION sync_store_tags();

UPDATE stores s SET tags = store_tags(s.store_id);</code></pre>
<ul>
<li>원천이 별도 테이블이 아니라 <code>stores</code>의 컬럼이면(예: <code>stores.parking_available</code>) <code>sync_store_tags()</code>를 그 컬럼에 걸면 안 된다. 함수가 <code>stores</code>를 다시 UPDATE해 트리거가 자기 자신을 부른다. 이 경우 <code>BEFORE INSERT OR UPDATE OF parking_available ON stores</code> 트리거에서 <code>NEW.tags</code>를 직접 계산한다. 가능하면 별도 테이블을 권한다</li>
<li>매장당 태그가 수백 개로 늘면 <code>gist__int_ops</code>가 커진 배열을 받지 못한다(<code>input array is too big</code>). 그때는 인덱스를 <code>gist__intbig_ops</code>로 다시 만들고 다시 측정한다. 지금(업무 4종 + 수십 종)은 필요 없다</li>
</ul>
<h3 id="23-성능-확인">2.3 성능 확인</h3>
<p>인덱스 구조가 그대로라 조건을 하나 더할 때마다 다시 잴 필요는 없다. 최악은 &quot;태그 하나하나는 흔한데 그 조합을 가진 매장이 없을 때&quot;로, 전국 4만 곳에서 약 4.3ms다(11.3). 매장 수 상한(4만 곳)이 바뀌거나 매장당 태그 수가 크게 늘 때만 다시 잰다.</p>
<h2 id="3-동적-조건영업-중-켜기">3. 동적 조건(영업 중) 켜기</h2>
<p>구현과 측정(40,000곳 최악 약 21ms, <code>STORE_NEAREST_SEARCH.md</code> 11.6)은 끝났다. 켜지 않은 이유는 <strong>데이터</strong>다. <code>store_hours</code>는 요일별 7행뿐이라 공휴일·임시 휴무를 표현할 수 없고, 영업시간이 없는 매장은 &quot;영업 중 아님&quot;으로 빠진다.</p>
<h3 id="31-켜기-전-확인할-데이터">3.1 켜기 전 확인할 데이터</h3>
<pre><code class="language-sql">-- 영업시간 입력률: 7행이 모두 있는 영업 매장의 비율
SELECT count(*) FILTER (WHERE h.cnt = 7) * 100.0 / count(*) AS full_week_pct,
       count(*) FILTER (WHERE h.cnt IS NULL) AS no_hours
FROM stores s
LEFT JOIN (SELECT store_id, count(*) AS cnt FROM store_hours GROUP BY store_id) h ON h.store_id = s.store_id
WHERE s.status = 'OPEN';

-- 휴무가 아닌데 시각이 비어 있는 행(영업 중 판단에서 빠진다)
SELECT count(*) FROM store_hours WHERE NOT is_closed AND (open_time IS NULL OR close_time IS NULL);</code></pre>
<h3 id="32-공휴일·임시-휴무를-더할-때-바꿀-것">3.2 공휴일·임시 휴무를 더할 때 바꿀 것</h3>
<table>
<thead>
<tr>
<th>층</th>
<th>파일 / 객체</th>
<th>할 일</th>
</tr>
</thead>
<tbody><tr>
<td>DB 테이블</td>
<td>새 테이블 <code>store_hour_exceptions(store_id, exception_date, open_time, close_time, is_closed)</code>, 기본키 <code>(store_id, exception_date)</code></td>
<td>날짜별 예외 영업시간. 공휴일은 매장마다 행을 넣거나(관리자·배치), 전국 공휴일 테이블 + 매장별 공휴일 정책 컬럼으로 나눌 수 있다. 기획과 정한다</td>
</tr>
<tr>
<td>Java 조건</td>
<td><code>store/repository/OpenNowCondition.java</code></td>
<td>레코드에 날짜(<code>LocalDate date</code>)를 더한다(<code>at(LocalDateTime)</code>이 이미 날짜를 갖고 있다). <code>toSql()</code>은 &quot;오늘 날짜 예외 행이 있으면 그 행으로, 없으면 요일 행으로&quot; 판단하도록 바꾼다. 자정을 넘기는 영업은 전날 날짜 예외 행도 본다. <code>parameters()</code>에 <code>openNowDate</code>, <code>openNowPreviousDate</code>를 더한다</td>
</tr>
<tr>
<td>Java 서비스</td>
<td><code>store/service/StoreSearchService.openNowCondition()</code></td>
<td>바꿀 것 없음. 이미 한국 시각(<code>STORE_ZONE</code>)으로 <code>LocalDateTime</code>을 넘긴다</td>
</tr>
<tr>
<td>설정</td>
<td><code>application.yml</code>(환경별) <code>store.search.open-now-filter-enabled: true</code></td>
<td>켜는 스위치. 기본값은 <code>StoreSearchProperties.openNowFilterEnabled</code>(<code>false</code>)</td>
</tr>
<tr>
<td>API</td>
<td>사용자 매장 검색 API(컨트롤러 미구현)</td>
<td>요청의 <code>openNow</code> 필드(<code>StoreNearbySearchRequest</code>)를 노출한다. 꺼져 있을 때는 <code>STORE400-4</code>로 거부한다</td>
</tr>
<tr>
<td>테스트</td>
<td><code>OpenNowConditionTest</code>, <code>StoreNearbyQueryRepositoryDatabaseTest</code>의 <code>영업_중_*</code> 테스트</td>
<td>예외 행 우선, 예외 휴무, 예외 날짜 자정 넘김, 예외 없는 날은 요일 행 그대로</td>
</tr>
</tbody></table>
<h3 id="33-켠-뒤-확인">3.3 켠 뒤 확인</h3>
<ul>
<li>실제 영업시간 데이터로 성능을 다시 잰다. 시간은 &quot;가까운 후보 중 영업 중 비율&quot;과 &quot;반경 안 매장 수&quot;로 정해지고, 반경 10km·6,000곳이 상한이다(측정 도구는 <code>STORE_NEAREST_SEARCH.md</code> 10절)</li>
<li><code>store_hour_exceptions</code>를 더했다면 조건이 매장마다 기본키 조회를 한 번 더 하므로 최악(전국 휴무) 시간이 늘어난다. 11.6의 최악 약 21ms와 비교한다</li>
</ul>
<hr />
<h1 id="2-최근접-매장-거리-계산-방식-결정-및-쿼리-실측-telme-68">2# 최근접 매장 거리 계산 방식 결정 및 쿼리 실측 (TELME-68)</h1>
<blockquote>
<p><strong>읽기 전에</strong></p>
<ul>
<li>측정 도구(<code>scripts/measure_store_nearby.py</code>, <code>src/benchmark</code>의 벤치마크 코드와 <code>./gradlew store*</code> 태스크)는 저장소에 넣지 않았다. 이 문서의 명령과 파일 이름은 측정 당시 도구 이름이고, 도구는 담당자가 따로 보관한다(10절).</li>
<li>측정 중에는 마이그레이션을 V8(좌표)·V9(업무 조합 부분 인덱스, 검토안)·V10(태그)로 나눴다. 최종 이력에는 채택한 것만 <code>V15__add_store_geography.sql</code>(좌표, 영업 중 매장 공간 인덱스)과 <code>V16__add_store_tags.sql</code>(태그 배열, 태그 공간 인덱스)로 남겼다. 업무 조합 부분 인덱스는 검토안이라 저장소에 없다.</li>
</ul>
</blockquote>
<h2 id="1-배경">1. 배경</h2>
<p>요구사항 FR-C2(현재 위치 기준 최근접 매장 계산)를 구현하면서, 기술 스택 표에 &quot;담당자 비교 후 확정&quot;으로 비어 있던 <strong>거리 계산 방식</strong>을 정한다. 이후 제휴 매장이 더해져 매장이 크게 늘고, 업무 종류·영업 중 같은 필터가 붙는 경우까지 고려했다.</p>
<ul>
<li>후보: Haversine 공식 SQL / PostgreSQL <code>earthdistance</code> 확장 / PostGIS</li>
<li>판단 기준: 정확도, 설치 부담(로컬·CI·RDS), 규모별 성능, 필터가 붙을 때의 최악 시간</li>
<li>성능 목표: 최근접 매장 조회 300ms 이내(NFR-1.2). 이 문서는 <strong>쿼리 단위</strong>까지만 잰다. API 전체 응답시간은 사용자용 매장 API 작업에서 확인한다</li>
</ul>
<p>결론부터: <strong>거리 계산은 모두 PostGIS로 하고, 검색은 KNN이다.</strong> 필터가 없으면 영업 중 매장 인덱스에서, 정적 조건(업무 종류와 앞으로 더할 매장 속성)이 있으면 매장 태그 배열과 위치를 함께 담은 인덱스 하나(<code>(geog, tags)</code>, V16)에서 가까운 곳을 꺼낸다. 동적 조건(영업 중)은 인덱스로 만들 수 없어 가까운 후보부터 확인하고 모자라면 반경 안을 모두 확인한다. 규모는 전국 최대 4만 곳, 반경 10km 안 최대 6천 곳으로 고정이고, 이 결정의 근거와 규모별 극단 케이스 실측은 11절에 모았다. 아래 문장은 검토안 2(업무 조합 부분 인덱스) 이전의 판정 과정이다. 필터가 없으면 반경 없이 순수 KNN, 있으면 반경(최대 10km) 안에서 조건 맞는 매장을 모두 계산한다. 국내 서비스 지역 밖이면 조회하지 않는다. 엣지케이스 19가지 중 18가지는 가상 100만 곳에서 가장 느린 값까지 300ms 안이었고, 업무 여러 개를 고르는 필터 경로는 여유가 부족해 개선안을 검토 중이다(7.4).</p>
<h2 id="2-후보-비교">2. 후보 비교</h2>
<table>
<thead>
<tr>
<th>기준</th>
<th>Haversine SQL</th>
<th>earthdistance</th>
<th>PostGIS</th>
</tr>
</thead>
<tbody><tr>
<td>지구 모델</td>
<td>구(평균 반지름 6,371,008.8m)</td>
<td>구(반지름 6,378,168m 고정)</td>
<td><code>&lt;-&gt;</code>는 구, <code>ST_Distance</code>는 타원체(WGS84)</td>
</tr>
<tr>
<td>국내 오차 (3절)</td>
<td>최대 0.26%</td>
<td>최대 0.37%</td>
<td>기준값</td>
</tr>
<tr>
<td>로컬·CI 설치</td>
<td>불필요</td>
<td><code>CREATE EXTENSION cube, earthdistance</code></td>
<td>이미지에 <code>postgresql-16-postgis-3</code> 추가 (<code>docker/postgres/Dockerfile</code>, CI는 서비스 컨테이너에 설치)</td>
</tr>
<tr>
<td>AWS RDS</td>
<td>불필요</td>
<td>지원</td>
<td>지원 (<code>rds_superuser</code> 권한 필요)</td>
</tr>
<tr>
<td>공간 인덱스</td>
<td>없음</td>
<td>GiST(<code>ll_to_earth</code>)</td>
<td>GiST + KNN 정렬(<code>&lt;-&gt;</code>): 가까운 순으로 꺼내다 N개를 채우면 멈춘다</td>
</tr>
<tr>
<td>필터 먼저 전략</td>
<td>가능</td>
<td>가능</td>
<td>가능</td>
</tr>
<tr>
<td>KNN 전략</td>
<td>불가</td>
<td>미확인</td>
<td>가능</td>
</tr>
</tbody></table>
<h2 id="3-정확도">3. 정확도</h2>
<p><code>scripts/measure_store_nearby.py --accuracy-only</code>로 국내 좌표 무작위 2,000쌍을 거리 구간별로 만들어 WGS84 타원체 기준 Vincenty 거리와 비교했다.</p>
<table>
<thead>
<tr>
<th>거리 구간</th>
<th>Haversine 최대 오차</th>
<th>평균</th>
<th>earthdistance 최대 오차</th>
<th>평균</th>
</tr>
</thead>
<tbody><tr>
<td>0.1–1km</td>
<td>0.257%</td>
<td>0.142%</td>
<td>0.370%</td>
<td>0.156%</td>
</tr>
<tr>
<td>1–10km</td>
<td>0.259%</td>
<td>0.141%</td>
<td>0.372%</td>
<td>0.154%</td>
</tr>
<tr>
<td>10–50km</td>
<td>0.257%</td>
<td>0.142%</td>
<td>0.369%</td>
<td>0.162%</td>
</tr>
</tbody></table>
<p>10km 거리에서 최대 26m 차이다. 매장 카드에 m 단위로 보여 주는 거리로서 충분하다. 거리가 0.3% 안쪽으로 붙은 두 매장은 방식에 따라 순서가 바뀔 수 있다(100만 건 측정에서 <code>ST_Distance</code>만 4·5번째 순서가 달랐다).</p>
<h2 id="4-필터-없는-쿼리-실측">4. 필터 없는 쿼리 실측</h2>
<h3 id="41-측정-방법">4.1 측정 방법</h3>
<ul>
<li>스크립트: <code>scripts/measure_store_nearby.py --postgis</code></li>
<li>규모마다 측정용 테이블(<code>bench_stores</code>, <code>stores</code>와 같은 컬럼 타입)을 트랜잭션 안에서 만들고 ROLLBACK 한다. 크기마다 psql 세션을 새로 연다(같은 세션에서 PostGIS 확장을 ROLLBACK 후 다시 만들면 <code>no spatial operator found</code> 에러가 난다)</li>
<li>가상 매장 분포: 60%는 9개 도시 중심 주변(표준편차 약 9km), 40%는 전국 균등, 2%는 폐업</li>
<li>기준점: 밀집(강남, 서면), 중간(대전), 희박(강원 산간). 반경 10km·50km, <code>LIMIT 5</code></li>
<li>값: <code>EXPLAIN (ANALYZE)</code>의 Planning + Execution Time. 조건마다 워밍업 5회 후 30회, 전체 3회 반복</li>
<li>환경: Apple M4, Podman(4 CPU, 6GB), PostgreSQL 16.14, PostGIS 3.6.4, <code>shared_buffers</code> 128MB, JIT 켬(기본값). 절대값은 RDS와 다르므로 <strong>방식 간 상대 비교</strong>로 읽는다</li>
</ul>
<h3 id="42-결과-강남-·-반경-50km-3회-중앙값-단위-ms">4.2 결과 (강남 · 반경 50km, 3회 중앙값, 단위 ms)</h3>
<table>
<thead>
<tr>
<th>방식</th>
<th>150건</th>
<th>2,000건</th>
<th>100만 건</th>
<th>100만 건 읽은 행</th>
</tr>
</thead>
<tbody><tr>
<td>Haversine + 사각형 선필터</td>
<td>0.08</td>
<td>0.52</td>
<td>92 (p95 111)</td>
<td>1,000,000</td>
</tr>
<tr>
<td>earthdistance + GiST</td>
<td>0.43</td>
<td>2.55</td>
<td>1,133</td>
<td>약 239,000</td>
</tr>
<tr>
<td>PostGIS <code>ST_DWithin</code> → <code>ST_Distance</code> 정렬</td>
<td>0.06</td>
<td>0.42</td>
<td>160</td>
<td>약 240,000</td>
</tr>
<tr>
<td>PostGIS KNN (<code>&lt;-&gt;</code>, 5개 먼저 뽑고 반경으로 거름)</td>
<td>0.03</td>
<td>0.03</td>
<td>0.31</td>
<td>5</td>
</tr>
</tbody></table>
<ul>
<li>150건·2,000건에서는 모든 방식이 3ms 이하다. 이 규모에서 PostGIS를 쓸 성능상 이유는 없다</li>
<li>100만 건에서는 KNN만 규모와 무관하게 빠르다. 반경으로 먼저 거르는 PostGIS(<code>ST_DWithin</code>)는 오히려 Haversine보다 느리다</li>
<li><strong>KNN은 <code>ORDER BY</code>가 <code>&lt;-&gt;</code> 하나일 때만 동작한다.</strong> <code>ORDER BY geog &lt;-&gt; pt, store_id</code>처럼 동점 정렬을 붙이면 전체 정렬로 바뀌어 100만 건에서 약 135ms가 된다</li>
<li>KNN도 완전히 일정하지는 않다. 강남 기준 방문한 인덱스 페이지가 2,000건 8개, 100만 건 37개였다(0.03 → 0.31ms). 밀집 지역일수록 확인할 인덱스 영역이 많다</li>
</ul>
<h2 id="5-필터가-붙을-때">5. 필터가 붙을 때</h2>
<p>필터 측정은 스크래치 스크립트로 1회만 돌렸다(저장소 미포함). 100만 건, 강남, 반경 50km, JIT 끔, 조건마다 5~7회 중앙값이다.</p>
<h3 id="51-knn은-필터를-먼저-적용할-수-없다">5.1 KNN은 필터를 먼저 적용할 수 없다</h3>
<p>공간 인덱스에는 위치만 있어서, KNN은 가까운 매장을 꺼내며 필터를 확인하고 안 맞으면 버린다. 조건에 맞는 매장이 드물거나 주변에 없으면 멀리까지 훑는다.</p>
<ul>
<li>반경 없는 KNN: 주변에 조건 맞는 매장이 없으면 <strong>약 1.5초</strong>(87만 행 확인)</li>
<li>KNN + 반경: 반경이 탐색 범위를 묶어 폭발하지는 않지만, 주변이 전부 조건에서 빠지면 반경 안을 다 훑는다. 강남 50km 안 약 24만 곳 → <strong>약 470ms</strong>. 활성 비율과 관계없이 &quot;반경 안 매장 수&quot;로 정해진다</li>
<li>옵티마이저에 맡기면 공간 조건의 선택도를 크게 틀린다(강남 50km 안 매장을 100곳으로 추정, 실제 약 24만 곳). 활성 10%에서 KNN이면 1ms인 쿼리에 &quot;필터 먼저&quot; 계획을 골라 87ms(JIT 켜면 187ms)가 됐다</li>
</ul>
<h3 id="52-필터-먼저는-조건에-맞는-매장-수에-비례한다">5.2 필터 먼저는 조건에 맞는 매장 수에 비례한다</h3>
<p>조건에 맞는 매장만 모아 거리를 구하는 방식. 분포와 관계없이 맞는 매장 수로 시간이 정해진다.</p>
<table>
<thead>
<tr>
<th>조건에 맞는 매장</th>
<th>필터 먼저</th>
</tr>
</thead>
<tbody><tr>
<td>50만 곳</td>
<td>129–156ms</td>
</tr>
<tr>
<td>1만–5만 곳</td>
<td>33–52ms</td>
</tr>
<tr>
<td>약 2,000곳</td>
<td>13–15ms</td>
</tr>
<tr>
<td>1,000곳 이하</td>
<td>1–2ms</td>
</tr>
</tbody></table>
<p>통과율이 100%인 필터(&quot;월요일 12:00 영업 중&quot;, 영업시간 테이블 700만 행 조인)에서는 필터 먼저가 PostGIS <code>&lt;-&gt;</code> 300ms, Haversine 391ms, <code>ST_Distance</code> 468ms, earthdistance 1,106ms였다. 같은 조건의 KNN + 반경은 0.26–0.42ms다. 시간의 대부분은 거리 계산이 아니라 영업시간 조인이었다(<code>&lt;-&gt;</code> 거리 계산만 하면 109ms).</p>
<h3 id="53-역전-지점">5.3 역전 지점</h3>
<p>평균적인 분포에서 두 방법은 조건에 맞는 매장 <strong>약 1,000–2,000곳(100만 곳 중 0.1–0.2%)</strong>에서 역전된다. 그보다 적으면 필터 먼저, 많으면 KNN이 빠르다. 최악의 분포(주변만 전부 탈락)에서는 KNN + 반경이 반경 안 매장 수만큼 느려진다.</p>
<h2 id="6-결정">6. 결정</h2>
<h3 id="61-검색-경로">6.1 검색 경로</h3>
<table>
<thead>
<tr>
<th>경우</th>
<th>경로</th>
<th>코드</th>
</tr>
</thead>
<tbody><tr>
<td>국내 서비스 지역 밖 (위도 33.0<del>38.7, 경도 124.5</del>132.0 밖)</td>
<td>DB를 조회하지 않고 빈 목록</td>
<td><code>StoreSearchService</code></td>
</tr>
<tr>
<td>필터 없음</td>
<td>반경 없이 KNN(<code>&lt;-&gt;</code>). 가까운 순으로 꺼내다 요청 개수를 채우면 멈춘다</td>
<td><code>StoreNearbyQueryRepository.findNearest</code></td>
</tr>
<tr>
<td>정적 조건만 (업무 종류, 앞으로 더할 매장 속성)</td>
<td>태그 조건을 인덱스 안에서 거르며 <code>(geog, tags)</code> 인덱스(V16)에서 KNN으로 가까운 곳을 꺼낸 뒤 반경으로 거른다</td>
<td><code>StoreNearbyQueryRepository.findNearestMatching</code></td>
</tr>
<tr>
<td>동적 필터(영업 중)가 섞임 — <strong>구현했지만 꺼 둠</strong>(8.9)</td>
<td>① 가까운 후보(요청 개수×10)를 KNN으로 꺼내며 조건 확인, 요청 개수를 채우면 끝 ② 못 채우면 반경 안에서 조건 맞는 매장을 모두 모아 정렬</td>
<td>① <code>findNearestCandidatesMatching</code> ② <code>findMatchingWithinRadius</code></td>
</tr>
</tbody></table>
<ul>
<li>필터가 없을 때와 있을 때를 나눠, 필터가 있는 경로만 따로 최적화할 수 있게 했다</li>
<li>필터 없는 KNN은 반경을 보지 않으므로 주변에 매장이 없으면 멀리 있는 매장이 나온다. 지도를 확대해도 화면 밖 매장이 결과에 들어갈 수 있다</li>
<li>&quot;필터 없음&quot;이어도 영업 중(<code>status = 'OPEN'</code>) 조건은 항상 붙는다. 고정 조건이라 공간 인덱스를 영업 중 매장만 담는 부분 인덱스로 만들어 KNN이 폐업 매장을 건너뛸 필요가 없게 했다(주변 5만 곳 폐업 시 65 → 4.6ms)</li>
<li>해외 좌표에서는 반경 없는 KNN이 인덱스를 거의 전부 훑었다(뉴욕 약 1.5초). 그래서 서비스 지역 밖이면 조회하지 않는다. 지역 안의 끝자락(독도, 해상 모서리)은 1ms 미만이었다</li>
<li>필터 있는 경로는 반경 상한 덕분에 읽는 양이 &quot;반경 안 매장 수&quot;로 묶인다. 규모별 전략(SMALL/LARGE, <code>store.search.scale</code>)을 두었다가 없앴다(7.2, 7.3). 비교에 쓴 SQL은 벤치마크 코드에만 남겼다</li>
<li>조건이 있는 쿼리는 <code>OFFSET 0</code>으로 KNN 탐색으로 바뀌지 못하게 고정한다(5.1). KNN 쿼리의 안쪽 <code>ORDER BY</code>는 <code>&lt;-&gt;</code> 하나만 둔다(4.2)</li>
</ul>
<h3 id="62-검색-반경-상한-10km">6.2 검색 반경 상한 10km</h3>
<p>10km는 사람이 매장을 찾아 이동할 만한 최대 거리로 정한 값이다(측정으로 정한 값이 아니다).</p>
<ul>
<li>반경은 필터가 있는 검색에만 적용한다. 지도 화면(카카오 지도 SDK)은 현재 축척에 맞는 반경을 넘긴다. 확대하면 10km보다 작아지고, 축소해도 10km를 넘지 않는다</li>
<li>축척을 넘기지 않는 호출(채팅 매장 안내 등)은 기본값 10km를 쓴다</li>
<li>검색 시간은 반경 안 매장 수에 비례하므로(7.3) 10km가 성능상 최악이다. 10km에서 목표 안이면 더 작은 반경은 자동으로 목표 안이다</li>
</ul>
<h3 id="63-필터">6.3 필터</h3>
<ul>
<li>지금은 거의 안 바뀌는 속성인 <strong>업무 종류</strong>만 지원한다. 여러 개를 고르면 모두 처리할 수 있는 매장만 남긴다</li>
<li>(검토안 1) 업무마다 <code>EXISTS</code>를 하나씩 뒀다. <code>IN (… GROUP BY … HAVING count(*) = n)</code> 형태는 후보 매장마다 집계를 다시 돌아 10만 곳에서 24초가 걸렸다(수정 후 17.8ms). 매장마다 업무 행을 한 번에 세는 상관 <code>count</code> 형태도 비교했지만 더 느렸다(100만 곳 강남, 업무 4개 314ms 대 244ms, psql 직접 실행)</li>
<li>(검토안 2, 채택 안 함) 매장별 가능 업무를 비트값 <code>stores.service_mask</code>로 두고 업무 조합 15가지마다 공간 부분 인덱스를 뒀다. 조건 종류가 하나 늘 때마다 인덱스가 두 배가 되어(10종이면 1,023개) 정적 조건이 늘어날 서비스에 맞지 않았다(11절)</li>
<li>(채택, V16) 정적 조건마다 태그 번호를 두고(<code>StoreTag</code>: NEW_LINE 1, PORT_IN 2, NAME_CHANGE 3, USIM_REISSUE 4) 매장별 태그 배열 <code>stores.tags int[]</code>를 트리거가 맞춘다. 조건은 <code>s.tags @&gt; '{2,4}'::int[]</code> 하나로, 여러 정적 조건을 골라도 한 조건으로 묶인다. 인덱스는 <code>gist (geog, tags gist__int_ops) WHERE status = 'OPEN'</code> 하나(<code>intarray</code> 확장)다. 정적 조건을 더하면 태그 번호와 <code>store_tags()</code>의 원천만 늘리고 인덱스는 그대로다</li>
<li>조건이 공간 인덱스를 갖는지(<code>backedBySpatialIndex</code>)로 경로를 고른다. 영업 중처럼 요청 시각마다 달라지는 조건은 인덱스로 만들 수 없어 후보 확인 → 반경 전체 확인 경로로 간다(8.9)</li>
<li>필터는 <code>StoreSearchCondition</code>으로 추가한다. 조건은 매장 별칭 <code>s</code>의 <code>store_id</code>만 참조하고 다른 테이블을 조회해 판단한다. 영업 중 조건(<code>OpenNowCondition</code>)은 SQL의 <code>now()</code> 대신 서비스가 한국 시각으로 정한 요일·시각을 파라미터로 넘긴다. 후보 확인과 반경 전체 확인이 같은 시각으로 판단하고, 테스트에서 시각을 고정할 수 있다</li>
</ul>
<h3 id="64-postgis-도입-범위">6.4 PostGIS 도입 범위</h3>
<ul>
<li><code>V15__add_store_geography.sql</code>: <code>postgis</code> 확장, <code>stores.geog</code>(위경도에서 계산되는 생성 컬럼), 영업 중 매장만 담는 GiST 부분 인덱스(<code>WHERE status = 'OPEN'</code>). 관리자 파트의 매장 등록·수정 코드는 바꿀 필요가 없다</li>
<li>로컬: <code>docker compose up -d --build</code>로 한 번 다시 빌드해야 한다. 빌드하지 않으면 V15에서 앱 기동이 실패한다. 태그 인덱스(V16)는 <code>intarray</code> 확장을 쓰는데 PostgreSQL 기본 배포(contrib)에 들어 있어 이미지 변경은 없다. RDS 적용 절차는 <code>docs/STORE_SEARCH_OPERATIONS.md</code> 1절</li>
<li>CI: 서비스 컨테이너에 <code>postgresql-16-postgis-3</code>을 설치하는 단계를 추가했다</li>
</ul>
<h3 id="65-쿼리-타임아웃">6.5 쿼리 타임아웃</h3>
<ul>
<li>매장 검색 쿼리에만 타임아웃을 건다(<code>store.search.query-timeout</code>, 기본 2초). 전용 <code>JdbcTemplate</code>이라 다른 도메인 쿼리에는 영향이 없다</li>
<li>넘으면 PostgreSQL이 쿼리를 취소하고(SQLState 57014) <code>STORE503-0</code>(&quot;검색 범위를 좁혀 다시 시도해 주세요&quot;)으로 응답한다</li>
<li>극단 조건이 목표를 넘는 것 자체보다, 느린 쿼리가 DB를 오래 붙잡아 다른 요청까지 느려지는 것을 막는 장치다</li>
</ul>
<h2 id="7-운영-코드-실측-gradlew-storebenchmark">7. 운영 코드 실측 (<code>./gradlew storeBenchmark</code>)</h2>
<p><code>src/benchmark/java/com/telme/store/benchmark/StoreSearchBenchmark.java</code>가 운영 저장소·서비스 코드를 그대로 호출한다. 가상 매장을 실제 <code>stores</code>에 넣고 업무를 <code>store_services</code>로 부여한 뒤 롤백한다(측정 전후 <code>VACUUM ANALYZE</code>). 시간은 JDBC 왕복을 포함한 앱 체감 시간이고, 조건마다 워밍업 2회 후 7회 중앙값(ms)이며 전체 1회 실행이다. 모든 결과에 반경, 반경 안 OPEN 매장 수, 그중 조건 맞는 수를 함께 기록한다. 모든 조건에서 방법끼리 같은 매장을 같은 순서로 돌려줬다. 환경은 Apple M4, Podman(4 CPU, 6GB), PostgreSQL 16.14, PostGIS 3.6.4, JIT 켬(기본값)이다.</p>
<h3 id="71-필터-없음-강남-반경-10km">7.1 필터 없음 (강남, 반경 10km)</h3>
<table>
<thead>
<tr>
<th>매장 수</th>
<th>Haversine</th>
<th>earthdistance</th>
<th>PostGIS(반경 안 전부 계산)</th>
<th>PostGIS KNN</th>
</tr>
</thead>
<tbody><tr>
<td>149 (시드)</td>
<td>0.56</td>
<td>0.96</td>
<td>0.54</td>
<td>0.44</td>
</tr>
<tr>
<td>2,121</td>
<td>0.81</td>
<td>1.83</td>
<td>0.52</td>
<td>0.39</td>
</tr>
<tr>
<td>98,156</td>
<td>15.5</td>
<td>32.0</td>
<td>4.99</td>
<td>0.48</td>
</tr>
<tr>
<td>980,122</td>
<td>90.9</td>
<td>381</td>
<td>78.3</td>
<td>0.66</td>
</tr>
</tbody></table>
<p>같은 일을 해도 PostGIS가 Haversine과 같거나 빠르고, earthdistance보다 빠르다. KNN은 규모와 거의 무관하다.</p>
<h3 id="72-합치기-전-비교-smalllarge-강남-반경-10km">7.2 합치기 전 비교: SMALL/LARGE (강남, 반경 10km)</h3>
<p>SMALL은 지금의 &quot;필터 있음&quot; 경로와 같다. LARGE는 조건 맞는 매장 수를 2,001곳까지 세서 2,000곳 이하면 필터 먼저, 초과면 가까운 5만 곳 후보 안에서 조건을 적용하던 경로다.</p>
<table>
<thead>
<tr>
<th>전체 매장</th>
<th>조건</th>
<th>SMALL</th>
<th>LARGE</th>
</tr>
</thead>
<tbody><tr>
<td>98,156</td>
<td>통과율 100%</td>
<td>8.34</td>
<td>21.1</td>
</tr>
<tr>
<td>98,156</td>
<td>가까운 절반 전부 탈락</td>
<td>6.28</td>
<td>17.8</td>
</tr>
<tr>
<td>980,122</td>
<td>통과율 100%</td>
<td>146</td>
<td>258</td>
</tr>
<tr>
<td>980,122</td>
<td>가까운 절반 전부 탈락</td>
<td>112</td>
<td>205</td>
</tr>
</tbody></table>
<table>
<thead>
<tr>
<th>조건 맞는 매장 (100만 곳)</th>
<th>필터 먼저</th>
<th>KNN 후보 상한</th>
<th>LARGE</th>
</tr>
</thead>
<tbody><tr>
<td>2,000</td>
<td>2.19</td>
<td>134</td>
<td>4.25</td>
</tr>
<tr>
<td>5,000</td>
<td>6.57</td>
<td>120</td>
<td>140</td>
</tr>
<tr>
<td>100,000</td>
<td>80.7</td>
<td>181</td>
<td>181</td>
</tr>
<tr>
<td>500,000</td>
<td>155</td>
<td>234</td>
<td>234</td>
</tr>
</tbody></table>
<ul>
<li>10만 곳에서 SMALL이 한계에 닿지 않았고, 100만 곳에서도 SMALL이 LARGE보다 빨랐다</li>
<li>2,000곳을 넘겨 KNN 후보 경로로 바꾸면 오히려 느려졌다. KNN 후보 경로가 이긴 곳은 희박 지역뿐이고, 거기서는 SMALL도 2.55ms다</li>
<li>그래서 전환 수치를 고치는 대신 LARGE를 없애고 한 경로로 합쳤다</li>
</ul>
<h3 id="73-비용-모델-반경-안-매장-수-×-1곳당-단가">7.3 비용 모델: 반경 안 매장 수 × 1곳당 단가</h3>
<p>반경을 1 · 2.5 · 5 · 10km로 바꿔(지도 축척을 바꾸는 것과 같다) 100만 곳 강남에서 쟀다. 반경 안 매장 수는 578 · 3,762 · 14,566 · 50,109곳이다.</p>
<table>
<thead>
<tr>
<th>경로</th>
<th>1km</th>
<th>2.5km</th>
<th>5km</th>
<th>10km</th>
<th>1곳당 단가</th>
</tr>
</thead>
<tbody><tr>
<td>필터 없음 KNN</td>
<td>0.47</td>
<td>0.46</td>
<td>0.54</td>
<td>0.81</td>
<td>거의 0</td>
</tr>
<tr>
<td>필터 있음(업무 1개), 통과율 100%</td>
<td>1.73</td>
<td>10.4</td>
<td>66.9</td>
<td>148</td>
<td>2.92µs</td>
</tr>
<tr>
<td>필터 있음(업무 1개), 주변 전부 탈락</td>
<td>1.45</td>
<td>7.34</td>
<td>26.1</td>
<td>103</td>
<td>2.07µs</td>
</tr>
<tr>
<td>KNN 후보 상한(없앤 경로), 주변 전부 탈락</td>
<td>2.18</td>
<td>12.7</td>
<td>51.9</td>
<td>216</td>
<td>4.35µs</td>
</tr>
<tr>
<td>필터 없음, 반경 안 전부 계산(비교용)</td>
<td>1.23</td>
<td>6.07</td>
<td>20.7</td>
<td>90.0</td>
<td>1.81µs</td>
</tr>
</tbody></table>
<ul>
<li>시간을 결정하는 변수는 전체 매장 수가 아니라 <strong>반경 안 매장 수</strong>다. 필터 있음(업무 1개, 통과율 100%)은 약 6ms + 2.92µs × 반경 안 매장 수다. 업무를 더 고르면 조건(<code>EXISTS</code>)이 늘어 단가가 커진다(7.4)</li>
<li>KNN 후보 상한은 후보를 하나씩 꺼내 조건을 확인해서 1곳당 4.35µs로, 같은 조건의 반경 먼저(2.07µs)보다 비싸다</li>
<li>반경이 작을수록 빠르므로 10km가 성능상 최악이다</li>
</ul>
<p><strong>기준 계산 (필터 있음, 업무 1개, 이 환경)</strong>: 기준 = (DB 쿼리 예산 − 고정비) ÷ 단가</p>
<table>
<thead>
<tr>
<th>DB 쿼리 예산</th>
<th>버티는 반경 안 매장 수</th>
</tr>
</thead>
<tbody><tr>
<td>100ms</td>
<td>약 3.2만 곳</td>
</tr>
<tr>
<td>150ms</td>
<td>약 4.9만 곳</td>
</tr>
<tr>
<td>200ms</td>
<td>약 6.6만 곳</td>
</tr>
</tbody></table>
<p>재검토 기준은 &quot;전체 매장 수&quot;가 아니라 <strong>&quot;반경 10km 안 최대 매장 수&quot;</strong>와 <strong>&quot;한 번에 고를 수 있는 업무 수&quot;</strong>다.</p>
<p><strong>기준 수치의 근거를 쌓는 순서</strong></p>
<ol>
<li>시간을 결정하는 변수를 찾고, 모든 측정에 함께 기록한다(여기서는 반경 안 매장 수)</li>
<li>변수를 3~4단계로 바꿔 단가와 고정비를 잰다</li>
<li>예산을 정하고 (예산 − 고정비) ÷ 단가로 기준을 계산한다. 예산(목표 300ms 중 DB 몫)은 팀이 정한다</li>
<li>실행 환경(스테이징 RDS)에서 <code>./gradlew storeBenchmark</code>로 단가만 다시 재면 같은 공식으로 기준이 다시 나온다</li>
<li>운영 데이터로 매장마다 반경 10km 안 매장 수를 세서 최댓값이 기준에 가까워지면 재검토한다</li>
</ol>
<h3 id="74-엣지케이스-최종-경로-운영-storesearchservice-가상-100만-곳">7.4 엣지케이스 (최종 경로, 운영 <code>StoreSearchService</code>, 가상 100만 곳)</h3>
<p>&quot;주변 매장 전부 폐업&quot;은 폐업 매장을 처음부터 폐업 상태로 넣은 별도 데이터셋이다(UPDATE로 바꾸면 VACUUM 전의 옛 행이 인덱스에 남아 운영과 다른 결과가 나온다). 해외 좌표는 서비스 지역 밖이라 조회하지 않는다.</p>
<table>
<thead>
<tr>
<th>엣지케이스</th>
<th>반경</th>
<th>반경 안 매장 (조건 맞는 / 전체)</th>
<th>중앙값</th>
<th>최대</th>
</tr>
</thead>
<tbody><tr>
<td>필터 없음 · 밀집</td>
<td>-</td>
<td>50,109 / 50,109</td>
<td>0.75</td>
<td>0.82</td>
</tr>
<tr>
<td>필터 없음 · 희박</td>
<td>-</td>
<td>936 / 936</td>
<td>0.51</td>
<td>0.57</td>
</tr>
<tr>
<td>필터 없음 · 주변에 매장 없음(해상)</td>
<td>-</td>
<td>0 / 0</td>
<td>0.43</td>
<td>0.45</td>
</tr>
<tr>
<td>필터 없음 · 해외 좌표(뉴욕)</td>
<td>-</td>
<td>0 / 0</td>
<td>0.01</td>
<td>0.01</td>
</tr>
<tr>
<td>필터 없음 · 국내 끝자락(독도)</td>
<td>-</td>
<td>0 / 0</td>
<td>0.55</td>
<td>0.68</td>
</tr>
<tr>
<td>필터 없음 · 국내 범위 남동 모서리</td>
<td>-</td>
<td>0 / 0</td>
<td>0.33</td>
<td>0.39</td>
</tr>
<tr>
<td>필터 없음 · 국내 범위 북동 모서리</td>
<td>-</td>
<td>0 / 0</td>
<td>0.34</td>
<td>0.41</td>
</tr>
<tr>
<td>필터 없음 · 지도 확대 1km</td>
<td>-</td>
<td>578 / 578</td>
<td>0.83</td>
<td>0.95</td>
</tr>
<tr>
<td>조건 맞는 매장 극소수 · 밀집</td>
<td>10km</td>
<td>5 / 50,109</td>
<td>65.0</td>
<td>72.0</td>
</tr>
<tr>
<td>조건 맞는 매장 극소수 · 반경 안 매장 없음</td>
<td>10km</td>
<td>0 / 0</td>
<td>0.27</td>
<td>0.28</td>
</tr>
<tr>
<td>주변 전부 탈락 · 밀집</td>
<td>10km</td>
<td>5 / 50,109</td>
<td>106</td>
<td>178</td>
</tr>
<tr>
<td>통과율 100% · 밀집</td>
<td>10km</td>
<td>50,109 / 50,109</td>
<td>152</td>
<td>157</td>
</tr>
<tr>
<td>통과율 100% · 희박</td>
<td>10km</td>
<td>936 / 936</td>
<td>2.62</td>
<td>3.49</td>
</tr>
<tr>
<td>통과율 100% · 지도 확대 1km</td>
<td>1km</td>
<td>578 / 578</td>
<td>1.84</td>
<td>2.61</td>
</tr>
<tr>
<td>업무 2개 · 하나가 극소수</td>
<td>10km</td>
<td>5 / 50,109</td>
<td>66.3</td>
<td>66.9</td>
</tr>
<tr>
<td>업무 2개 · 둘 다 통과율 100%</td>
<td>10km</td>
<td>50,109 / 50,109</td>
<td>248</td>
<td>350</td>
</tr>
<tr>
<td>업무 4개 · 모두 통과율 100%</td>
<td>10km</td>
<td>50,109 / 50,109</td>
<td>222</td>
<td>246</td>
</tr>
<tr>
<td>필터 없음 · 주변 매장 전부 폐업</td>
<td>-</td>
<td>0 / 0</td>
<td>3.92</td>
<td>4.48</td>
</tr>
<tr>
<td>필터 있음 · 주변 매장 전부 폐업</td>
<td>10km</td>
<td>0 / 0</td>
<td>16.1</td>
<td>17.0</td>
</tr>
</tbody></table>
<ul>
<li>필터 없는 경로는 모든 경우 최대 4.48ms다</li>
<li>필터 있는 경로는 &quot;업무 2개 · 둘 다 통과율 100%&quot;이 한 번 350ms로 튀었다. 중앙값은 필터 있는 경로 최대 248ms로, 튀는 순간 목표를 넘을 만큼 여유가 없다</li>
</ul>
<p><strong>개선안: 업무 비트값 컬럼 (미적용)</strong>. 매장마다 가능 업무를 비트값 하나(<code>service_mask</code>)로 들고 있으면 업무 조건이 컬럼 비교 하나가 된다. 같은 100만 곳 데이터로 psql을 3번 직접 실행한 비교(강남, 반경 10km, 모든 매장이 모든 업무 가능)는 다음과 같다.</p>
<table>
<thead>
<tr>
<th>업무 조건</th>
<th>지금 (EXISTS)</th>
<th>비트값 컬럼</th>
<th>조건 없음 (하한)</th>
</tr>
</thead>
<tbody><tr>
<td>업무 2개</td>
<td>122–222</td>
<td>54–72</td>
<td>53–56</td>
</tr>
<tr>
<td>업무 4개</td>
<td>170–203</td>
<td>54–58</td>
<td>53–56</td>
</tr>
</tbody></table>
<p>대신 <code>stores</code>에 컬럼이 늘고 <code>store_services</code>가 바뀔 때 트리거로 동기화해야 한다.</p>
<h2 id="8-요청-분포-기반-판정-gradlew-storeworkloadbenchmark">8. 요청 분포 기반 판정 (<code>./gradlew storeWorkloadBenchmark</code>)</h2>
<p>7절은 조건 하나씩(최악 포함)을 잰다. 이 절은 &quot;실제로 들어올 요청들&quot;이 목표를 지키는지를 본다. 극단 조건은 실패해도 되지만, 흔한 요청이 느리면 안 되기 때문이다.</p>
<h3 id="81-가정">8.1 가정</h3>
<table>
<thead>
<tr>
<th>가정</th>
<th>값</th>
<th>근거 / 바꿀 때</th>
</tr>
</thead>
<tbody><tr>
<td>매장 데이터</td>
<td>공공데이터 상가(상권)정보 좌표 약 300만 곳. 반경 10km 안 최대 45만~65만 곳</td>
<td>제휴 매장을 &quot;소비자 대상 사업자 전체&quot;로 본 최대 가정. 실제 제휴 범위가 정해지면 바꾼다</td>
</tr>
<tr>
<td>요청 위치</td>
<td>무작위 매장 좌표 주변 표준편차 1km</td>
<td>상권이 많은 곳에 요청도 많다고 보는 가정(인구 자료 대용). 실제 로그가 생기면 로그 분포로 바꾼다</td>
</tr>
<tr>
<td>필터 사용</td>
<td>요청의 50%</td>
<td>기획과 합의 필요</td>
</tr>
<tr>
<td>고르는 업무 개수</td>
<td>1개 70%, 2개 20%, 3개 7%, 4개 3%</td>
<td>기획과 합의 필요</td>
</tr>
<tr>
<td>반경 (필터 있을 때)</td>
<td>축척 없음(10km) 40%, 1km 20%, 2.5km 20%, 5km 20%</td>
<td>채팅 매장 안내와 지도 확대 비율. 기획과 합의 필요</td>
</tr>
<tr>
<td>매장별 가능 업무</td>
<td>4개 40%, 3개 30%, 2개 20%, 1개 10%</td>
<td><code>scripts/generate_stores.py</code>의 비중</td>
</tr>
<tr>
<td>환경</td>
<td>로컬(Apple M4, Podman 4 CPU / 6GB), 단건과 동시 8건</td>
<td>운영 판정은 스테이징 RDS에서 다시 한다</td>
</tr>
</tbody></table>
<h3 id="82-합격-기준-제안-팀-합의-필요">8.2 합격 기준 (제안, 팀 합의 필요)</h3>
<table>
<thead>
<tr>
<th>기준</th>
<th>값</th>
</tr>
</thead>
<tbody><tr>
<td>p50</td>
<td>100ms 이하</td>
</tr>
<tr>
<td>p95</td>
<td>300ms 이하 (NFR-1.2를 p95로 해석)</td>
</tr>
<tr>
<td>p99</td>
<td>1초 이하</td>
</tr>
<tr>
<td>극단</td>
<td>쿼리 타임아웃(2초) 안에 끝나거나 <code>STORE503-0</code>으로 응답. DB를 붙잡지 않는다</td>
</tr>
<tr>
<td>정확성</td>
<td>모든 경우 올바른 매장·순서 (DB 테스트와 벤치마크 결과 대조로 확인)</td>
</tr>
</tbody></table>
<h3 id="83-측정-방법">8.3 측정 방법</h3>
<ol>
<li><strong>요청 분포 벤치마크 (주 판정)</strong>: 8.1의 가정대로 요청 2,000건(워밍업 200건 별도)을 뽑아 운영 <code>StoreSearchService</code>로 실행한다. 단건과 동시 8건 두 번 돈다. 필터 요청 4건 중 1건은 측정이 끝난 뒤 반경 안 매장 수를 따로 세서 밀도별로 나눠 본다</li>
<li><strong>엣지케이스 (상한 확인)</strong>: 7.4. 목표가 아니라 &quot;타임아웃 안에 끝나는가, 결과가 맞는가&quot;로 본다</li>
<li><strong>부하 테스트 (미진행)</strong>: API(T3)가 생기면 k6 등으로 API 전체 기준을 잰다</li>
</ol>
<p>측정 데이터는 측정 전용 DB(<code>telme_workload</code>)에 한 번 적재하고 계속 쓴다. 개발 DB와 분리돼 있고, DB 이름에 <code>workload</code>가 없으면 적재를 거부한다.</p>
<h3 id="84-결과-가상-300만-곳-공공데이터와-같은-형식의-가상-좌표-강남-반경-10km-안-648771곳">8.4 결과: 가상 300만 곳 (공공데이터와 같은 형식의 가상 좌표, 강남 반경 10km 안 648,771곳)</h3>
<p>실제 공공데이터를 받기 전, 같은 CSV 형식의 가상 좌표 약 295만 곳으로 적재부터 측정까지 전체 흐름을 검증했다. 적재는 70초(COPY 약 6초, 인덱스와 업무 부여가 나머지)가 걸렸다.</p>
<table>
<thead>
<tr>
<th>실행</th>
<th>p50</th>
<th>p95</th>
<th>p99</th>
<th>300ms 초과</th>
<th>타임아웃</th>
<th>처리량</th>
<th>판정</th>
</tr>
</thead>
<tbody><tr>
<td>단건</td>
<td>2.14</td>
<td>650</td>
<td>1,121</td>
<td>192건</td>
<td>1건</td>
<td>10.3건/초</td>
<td>불합격 (p95, p99)</td>
</tr>
<tr>
<td>동시 8건</td>
<td>5.18</td>
<td>1,767</td>
<td>2,014</td>
<td>315건</td>
<td>91건</td>
<td>36.8건/초</td>
<td>불합격</td>
</tr>
</tbody></table>
<p>단건 실행, 조건별(ms):</p>
<table>
<thead>
<tr>
<th>구분</th>
<th>요청 수</th>
<th>p50</th>
<th>p95</th>
<th>p99</th>
<th>300ms 초과</th>
<th>타임아웃</th>
</tr>
</thead>
<tbody><tr>
<td>필터 있음</td>
<td>996</td>
<td>50.1</td>
<td>1,000</td>
<td>1,350</td>
<td>192</td>
<td>1</td>
</tr>
<tr>
<td>필터 없음</td>
<td>1,004</td>
<td>1.33</td>
<td>2.26</td>
<td>3.10</td>
<td>0</td>
<td>0</td>
</tr>
<tr>
<td>반경 1.0km</td>
<td>226</td>
<td>8.35</td>
<td>61.4</td>
<td>77.7</td>
<td>0</td>
<td>0</td>
</tr>
<tr>
<td>반경 2.5km</td>
<td>184</td>
<td>23.1</td>
<td>220</td>
<td>264</td>
<td>1</td>
<td>0</td>
</tr>
<tr>
<td>반경 5.0km</td>
<td>210</td>
<td>67.5</td>
<td>497</td>
<td>772</td>
<td>53</td>
<td>0</td>
</tr>
<tr>
<td>반경 10.0km</td>
<td>376</td>
<td>159</td>
<td>1,183</td>
<td>1,578</td>
<td>138</td>
<td>1</td>
</tr>
<tr>
<td>반경 안 1만 곳 미만</td>
<td>121</td>
<td>12.7</td>
<td>49.4</td>
<td>59.9</td>
<td>0</td>
<td>0</td>
</tr>
<tr>
<td>반경 안 1만~5만 곳</td>
<td>42</td>
<td>77.5</td>
<td>183</td>
<td>242</td>
<td>0</td>
<td>0</td>
</tr>
<tr>
<td>반경 안 5만~20만 곳</td>
<td>32</td>
<td>207</td>
<td>438</td>
<td>477</td>
<td>10</td>
<td>0</td>
</tr>
<tr>
<td>반경 안 20만 곳 이상</td>
<td>39</td>
<td>741</td>
<td>1,350</td>
<td>1,471</td>
<td>39</td>
<td>0</td>
</tr>
</tbody></table>
<ul>
<li><strong>필터 없는 요청은 300만 곳에서도 p95 2.26ms</strong>(동시 8건 6.35ms)로 통과한다</li>
<li><strong>필터 있는 요청이 불합격의 전부</strong>다. 반경이 넓고(10km) 반경 안 매장이 많을수록(20만 곳 이상은 전부 300ms 초과) 느리다. 이 가정에서 &quot;서울 + 필터 + 반경 10km&quot;는 극단이 아니라 흔한 요청이다</li>
<li>동시 실행에서는 쿼리들이 CPU를 나눠 써 필터 요청 91건이 2초 타임아웃에 걸렸다</li>
</ul>
<h3 id="85-개선안-시제품-업무-조합별-부분-인덱스--knn">8.5 개선안 시제품: 업무 조합별 부분 인덱스 + KNN</h3>
<p>매장별 가능 업무를 비트값(<code>service_mask</code>)으로 두고, 업무 4개의 조합 15가지마다 &quot;그 업무를 모두 하는 영업 매장&quot;만 담은 공간 부분 인덱스를 만든다. 요청 조합의 인덱스에서 KNN으로 가까운 5곳을 뽑은 뒤 반경으로 거른다. 인덱스에 조건 맞는 매장만 있어서 KNN이 버릴 매장이 없고, 반경 안에서 가까운 5곳과 결과가 같다. 같은 300만 곳 데이터에 복사본 테이블을 만들어 psql로 잰 값이다(4회 중 첫 회 제외 중앙값, ms).</p>
<table>
<thead>
<tr>
<th>기준점</th>
<th>업무</th>
<th>반경</th>
<th>지금 방식</th>
<th>시제품</th>
<th>결과 일치</th>
</tr>
</thead>
<tbody><tr>
<td>강남</td>
<td>1개</td>
<td>10km</td>
<td>1,807–1,851</td>
<td>0.76–1.06</td>
<td>일치</td>
</tr>
<tr>
<td>강남</td>
<td>2개</td>
<td>10km</td>
<td>3,060</td>
<td>0.62</td>
<td>일치</td>
</tr>
<tr>
<td>강남</td>
<td>4개</td>
<td>10km</td>
<td>3,285</td>
<td>0.71</td>
<td>일치</td>
</tr>
<tr>
<td>서울 중심</td>
<td>1~4개</td>
<td>1 · 5 · 10km</td>
<td>39–1,445</td>
<td>0.45–1.13</td>
<td>일치</td>
</tr>
<tr>
<td>강원</td>
<td>1~4개</td>
<td>1 · 5 · 10km</td>
<td>-</td>
<td>0.11–0.23</td>
<td>-</td>
</tr>
</tbody></table>
<ul>
<li>모든 조합·반경·밀도에서 1.1ms 이하였다</li>
<li>반경 조건(<code>ST_DWithin</code>)을 KNN과 같은 WHERE에 넣으면 옵티마이저가 &quot;반경 안 전부 모아 정렬&quot;을 골라 100~165ms가 됐다. KNN 5곳을 먼저 뽑고 반경으로 거르는 형태여야 한다</li>
<li>비용: 300만 곳에서 인덱스 15개가 약 1.8GB(기존 공간 인덱스 209MB의 약 9배), 만드는 데 1분 32초. 매장·업무가 바뀔 때마다 해당 인덱스들이 갱신된다</li>
<li>업무 종류가 늘면 조합이 2배씩 늘어난다(5종 31개, 6종 63개). 그때는 업무별 인덱스 + 나머지 비트 확인으로 바꾼다</li>
<li>부분 인덱스는 조건 값이 SQL에 상수로 있어야 쓰인다. 비트값을 바인드 파라미터로 넘기면 준비문의 일반 계획에서 인덱스를 못 쓸 수 있어, 열거형에서 만든 상수로 SQL에 넣어야 한다</li>
<li>영업 중 같은 시간 조건은 요청 시각마다 달라져 인덱스에 미리 넣을 수 없다. 그 조건이 붙으면 다른 설계가 필요하다</li>
</ul>
<h3 id="86-결론-가상-데이터-기준">8.6 결론 (가상 데이터 기준)</h3>
<ul>
<li>8.1의 가정(300만 곳, 반경 10km 안 최대 65만 곳, 요청 절반이 필터 사용)에서 <strong>지금 설계는 p95 기준 불합격</strong>이다. 필터 없는 경로는 합격이고, 필터 있는 경로가 반경 안 매장 수에 비례해 느려지는 것이 원인이다</li>
<li>업무 조합별 부분 인덱스로 바꾸면 필터 있는 경로도 1ms 수준이 된다(시제품). 대가는 인덱스 저장 공간(약 9배)과 비트값 컬럼 동기화(트리거)다</li>
<li><strong>재검토 조건</strong>: 실제 제휴 매장 데이터의 반경 10km 안 최대 매장 수가 약 5만 곳(7.3의 150ms 예산 기준)을 넘으면 개선안을 적용한다. 넘지 않으면 지금 설계로 충분하다</li>
</ul>
<h3 id="87-결과-실제-공공데이터-소상공인-상가상권정보-2026-06-2772484곳">8.7 결과: 실제 공공데이터 (소상공인 상가(상권)정보 2026-06, 2,772,484곳)</h3>
<p>16개 시도 CSV를 108초에 적재했다(건너뛴 행 0). 가정은 8.1과 같다(매장별 가능 업무는 가상으로 부여).</p>
<p>반경 안 OPEN 매장 수:</p>
<table>
<thead>
<tr>
<th>지점</th>
<th>1km</th>
<th>5km</th>
<th>10km</th>
</tr>
</thead>
<tbody><tr>
<td>서울시청</td>
<td>13,755</td>
<td>100,675</td>
<td>352,779</td>
</tr>
<tr>
<td>강남역</td>
<td>17,488</td>
<td>112,375</td>
<td>306,794</td>
</tr>
<tr>
<td>홍대입구</td>
<td>12,836</td>
<td>91,135</td>
<td>294,565</td>
</tr>
<tr>
<td>잠실</td>
<td>5,086</td>
<td>88,587</td>
<td>265,927</td>
</tr>
<tr>
<td>부산 서면</td>
<td>10,544</td>
<td>51,558</td>
<td>125,932</td>
</tr>
<tr>
<td>대전 둔산</td>
<td>6,951</td>
<td>50,090</td>
<td>77,632</td>
</tr>
<tr>
<td>강원 산간</td>
<td>4</td>
<td>124</td>
<td>1,053</td>
</tr>
</tbody></table>
<table>
<thead>
<tr>
<th>실행</th>
<th>p50</th>
<th>p95</th>
<th>p99</th>
<th>300ms 초과</th>
<th>타임아웃</th>
<th>처리량</th>
<th>판정</th>
</tr>
</thead>
<tbody><tr>
<td>단건</td>
<td>1.72</td>
<td>395</td>
<td>1,038</td>
<td>149건</td>
<td>0건</td>
<td>13.5건/초</td>
<td>불합격 (p95, p99)</td>
</tr>
<tr>
<td>동시 8건</td>
<td>4.47</td>
<td>1,421</td>
<td>2,012</td>
<td>317건</td>
<td>69건</td>
<td>38.4건/초</td>
<td>불합격</td>
</tr>
</tbody></table>
<p>단건 실행, 조건별(ms):</p>
<table>
<thead>
<tr>
<th>구분</th>
<th>요청 수</th>
<th>p50</th>
<th>p95</th>
<th>p99</th>
<th>300ms 초과</th>
<th>타임아웃</th>
</tr>
</thead>
<tbody><tr>
<td>필터 없음</td>
<td>1,004</td>
<td>1.01</td>
<td>1.83</td>
<td>2.40</td>
<td>0</td>
<td>0</td>
</tr>
<tr>
<td>필터 있음</td>
<td>996</td>
<td>44.9</td>
<td>902</td>
<td>1,152</td>
<td>149</td>
<td>0</td>
</tr>
<tr>
<td>반경 1.0km</td>
<td>226</td>
<td>8.32</td>
<td>32.7</td>
<td>59.5</td>
<td>0</td>
<td>0</td>
</tr>
<tr>
<td>반경 2.5km</td>
<td>184</td>
<td>31.3</td>
<td>119</td>
<td>178</td>
<td>0</td>
<td>0</td>
</tr>
<tr>
<td>반경 5.0km</td>
<td>210</td>
<td>71.9</td>
<td>347</td>
<td>419</td>
<td>30</td>
<td>0</td>
</tr>
<tr>
<td>반경 10.0km</td>
<td>376</td>
<td>128</td>
<td>1,047</td>
<td>1,297</td>
<td>119</td>
<td>0</td>
</tr>
<tr>
<td>반경 안 1만 곳 미만</td>
<td>113</td>
<td>13.5</td>
<td>46.1</td>
<td>51.7</td>
<td>0</td>
<td>0</td>
</tr>
<tr>
<td>반경 안 1만~5만 곳</td>
<td>64</td>
<td>67.9</td>
<td>164</td>
<td>232</td>
<td>0</td>
<td>0</td>
</tr>
<tr>
<td>반경 안 5만~20만 곳</td>
<td>43</td>
<td>305</td>
<td>718</td>
<td>746</td>
<td>23</td>
<td>0</td>
</tr>
<tr>
<td>반경 안 20만 곳 이상</td>
<td>14</td>
<td>967</td>
<td>1,088</td>
<td>1,088</td>
<td>14</td>
<td>0</td>
</tr>
</tbody></table>
<ul>
<li>실제 서울 도심의 반경 10km 안은 약 26만<del>35만 곳으로, 가상 가정(약 65만 곳)보다 적다. 그래도 7.3의 재검토 기준(약 5만 곳)의 5</del>7배다</li>
<li>가상 데이터와 결론이 같다: 필터 없는 요청은 p95 1.83ms로 합격, 필터 있는 요청은 반경 5km 이상 · 반경 안 5만 곳 이상에서 목표를 넘는다</li>
<li><strong>이 가정(제휴 매장 = 전국 상가 전체)에서는 8.5의 개선안 적용이 필요하다.</strong> 제휴 매장이 이보다 훨씬 적으면(반경 10km 안 약 5만 곳 이하) 지금 설계로 충분하다</li>
</ul>
<h3 id="88-제휴-매장-규모-판정과-최종-전략-전국-33만4만-곳-반경-10km-안-4천6천-곳">8.8 제휴 매장 규모 판정과 최종 전략 (전국 3.3만<del>4만 곳, 반경 10km 안 4천</del>6천 곳)</h3>
<blockquote>
<p>검토안 2(업무 조합 부분 인덱스) 시점의 기록이다. 정적 조건이 늘면 인덱스가 2배씩 늘어 태그 배열 + 인덱스 1개(V16)로 바꿨고, 벤치마크 <code>storePartnerScaleBenchmark</code>도 <code>storeScaleBenchmark</code>로 대체했다. 최종 결정과 수치는 11절에 있다.</p>
</blockquote>
<p>실제 제휴 매장 규모 추정(전국 3.3만<del>4만 곳, 반경 10km 안 최대 4천</del>6천 곳)에 맞춰, 실제 공공데이터 좌표에서 1.44%를 무작위로 뽑아 39,718곳(시드 포함)을 만들었다. 실제 분포를 줄인 것이라 서울시청 반경 10km 안 5,074곳, 강남역 4,364곳이다. 이 규모에서 필터 경로를 <strong>업무 조합별 부분 인덱스 + KNN</strong>으로 바꿨다(검토안 2, 당시 <code>findNearestMatching</code>).</p>
<p><strong>엣지케이스 (<code>./gradlew storePartnerScaleBenchmark</code>, 조건마다 워밍업 3회 후 15회, ms)</strong>. 운영 경로는 <code>StoreSearchService</code>를 그대로 호출한 값이고, 이전 방식 두 가지는 같은 조건의 비교용이다. 모든 경우 세 방식의 결과(매장과 순서)가 같았다. &quot;주변 전부 탈락&quot;, &quot;전국 10곳&quot;, &quot;통과율 100%&quot;는 트랜잭션 안에서 데이터를 바꿔 잰 뒤 롤백했다.</p>
<table>
<thead>
<tr>
<th>엣지케이스</th>
<th>반경 안 매장 (조건 맞는 / 전체)</th>
<th>운영 경로 중앙값 / 최대</th>
<th>반경 먼저 + 비트 조건</th>
<th>반경 먼저 + EXISTS (이전)</th>
</tr>
</thead>
<tbody><tr>
<td>필터 없음 · 가장 밀집(서울시청)</td>
<td>5,074 / 5,074</td>
<td>0.73 / 0.83</td>
<td>-</td>
<td>-</td>
</tr>
<tr>
<td>필터 없음 · 밀집(강남역)</td>
<td>4,364 / 4,364</td>
<td>0.76 / 0.85</td>
<td>-</td>
<td>-</td>
</tr>
<tr>
<td>필터 없음 · 광역시(부산 서면)</td>
<td>1,729 / 1,729</td>
<td>0.72 / 0.98</td>
<td>-</td>
<td>-</td>
</tr>
<tr>
<td>필터 없음 · 희박(강원 산간)</td>
<td>13 / 13</td>
<td>0.66 / 0.71</td>
<td>-</td>
<td>-</td>
</tr>
<tr>
<td>필터 없음 · 주변에 매장 없음(서해)</td>
<td>0 / 0</td>
<td>0.63 / 0.87</td>
<td>-</td>
<td>-</td>
</tr>
<tr>
<td>필터 없음 · 국내 끝자락(독도)</td>
<td>0 / 0</td>
<td>0.60 / 0.75</td>
<td>-</td>
<td>-</td>
</tr>
<tr>
<td>필터 없음 · 서비스 지역 밖(뉴욕)</td>
<td>0 / 0</td>
<td>0.06 / 0.07</td>
<td>-</td>
<td>-</td>
</tr>
<tr>
<td>업무 1개 · 가장 밀집 · 10km</td>
<td>3,803 / 5,074</td>
<td>0.74 / 1.02</td>
<td>3.47</td>
<td>8.09</td>
</tr>
<tr>
<td>업무 2개 · 가장 밀집 · 10km</td>
<td>2,960 / 5,074</td>
<td>0.63 / 0.81</td>
<td>2.74</td>
<td>10.0</td>
</tr>
<tr>
<td>업무 4개 · 가장 밀집 · 10km</td>
<td>2,026 / 5,074</td>
<td>0.64 / 0.72</td>
<td>2.15</td>
<td>12.6</td>
</tr>
<tr>
<td>업무 4개 · 밀집(강남역) · 10km</td>
<td>1,718 / 4,364</td>
<td>0.61 / 0.68</td>
<td>2.02</td>
<td>10.6</td>
</tr>
<tr>
<td>업무 1개 · 가장 밀집 · 지도 확대 1km</td>
<td>126 / 173</td>
<td>0.62 / 0.72</td>
<td>0.41</td>
<td>0.49</td>
</tr>
<tr>
<td>업무 4개 · 희박(강원 산간) · 10km</td>
<td>5 / 13</td>
<td>0.54 / 0.59</td>
<td>0.28</td>
<td>0.27</td>
</tr>
<tr>
<td>업무 1개 · 반경 안 매장 없음(서해)</td>
<td>0 / 0</td>
<td>0.61 / 0.69</td>
<td>0.21</td>
<td>0.20</td>
</tr>
<tr>
<td>업무 4개 · 국내 끝자락(독도)</td>
<td>0 / 0</td>
<td>0.59 / 0.69</td>
<td>0.18</td>
<td>0.18</td>
</tr>
<tr>
<td>업무 1개 · 서비스 지역 밖(뉴욕)</td>
<td>0 / 0</td>
<td>0.04 / 0.06</td>
<td>-</td>
<td>-</td>
</tr>
<tr>
<td>업무 1개 · 가장 밀집 · 주변 유심 매장 0곳</td>
<td>0 / 5,074</td>
<td>1.36 / 1.62</td>
<td>1.15</td>
<td>6.21</td>
</tr>
<tr>
<td>업무 1개 · 가장 밀집 · 전국에 유심 매장 10곳</td>
<td>5 / 5,074</td>
<td>1.42 / 1.45</td>
<td>0.70</td>
<td>7.41</td>
</tr>
<tr>
<td>업무 4개 · 가장 밀집 · 모든 매장이 4개 가능</td>
<td>5,074 / 5,074</td>
<td>0.40 / 0.48</td>
<td>4.66</td>
<td>17.3</td>
</tr>
</tbody></table>
<p><strong>요청 분포 (<code>./gradlew storeWorkloadBenchmark</code>, 8.1과 같은 가정)</strong></p>
<table>
<thead>
<tr>
<th>실행</th>
<th>p50</th>
<th>p95</th>
<th>p99</th>
<th>최대</th>
<th>처리량</th>
<th>판정</th>
</tr>
</thead>
<tbody><tr>
<td>단건</td>
<td>0.46</td>
<td>0.61</td>
<td>0.76</td>
<td>3.23</td>
<td>2,073건/초</td>
<td>합격</td>
</tr>
<tr>
<td>동시 8건</td>
<td>1.37</td>
<td>2.92</td>
<td>6.67</td>
<td>32.0</td>
<td>4,762건/초</td>
<td>합격</td>
</tr>
</tbody></table>
<ul>
<li>엣지케이스 19가지 모두 운영 경로 최대 1.62ms로, 목표 300ms의 1% 미만이다</li>
<li>요청 분포 판정은 필터 유무·업무 개수·반경과 관계없이 p95 3.3ms 이하로 합격이다</li>
<li>이 규모에서 조합 인덱스 15개는 합계 50MB(기존 영업 중 인덱스 5MB, 테이블 15MB)다. 업무 4개를 모두 하는 매장은 15개 인덱스 모두에 들어가서 약 10배가 된다</li>
<li>반경 1km 이하·매장이 거의 없는 곳에서는 반경 먼저 방식이 조금 빠르지만(0.2 대 0.6ms) 둘 다 1ms 미만이다</li>
</ul>
<p><strong>동작 원리 (서울시청, 유심 재발급, 반경 10km, <code>EXPLAIN (ANALYZE, BUFFERS)</code> 실측)</strong></p>
<ul>
<li>조합 인덱스는 PostGIS 공간 인덱스(GiST)에 조건을 붙인 부분 인덱스다. <code>idx_stores_geog_services_8</code>(검토안 2)에는 영업 중이면서 유심 재발급이 되는 29,753곳만 들어 있다(영업 매장 39,718곳). 조건이 안 맞는 매장은 트리에 없다</li>
<li>쿼리 조건 <code>(s.service_mask &amp; 8) = 8</code>이 인덱스 조건과 같은 식의 상수라서(당시 조건 클래스 <code>ServiceTypeCondition.toSql()</code>) 옵티마이저가 이 인덱스를 고른다</li>
<li><code>ORDER BY geog &lt;-&gt; 기준점 LIMIT 5</code>는 인덱스를 매장 수만큼 거르는 게 아니라, 트리의 상자를 기준점에서 가까운 순서로 열다가 5곳을 채우면 멈춘다. 거리를 계산하는 건 열어 본 칸에 든 매장뿐이다</li>
</ul>
<table>
<thead>
<tr>
<th>방식</th>
<th>읽은 인덱스 페이지</th>
<th>거리를 계산한 매장</th>
<th>시간</th>
</tr>
</thead>
<tbody><tr>
<td>조합 인덱스 KNN (운영)</td>
<td>13 / 275</td>
<td>열어 본 칸의 매장만</td>
<td>0.07ms</td>
</tr>
<tr>
<td>반경 안 모두 모아 계산</td>
<td>상자 안 후보 5,275곳</td>
<td>반경 안 3,803곳 전부</td>
<td>2.5ms</td>
</tr>
</tbody></table>
<p><strong>연결별 첫 KNN 검색은 인덱스 전체를 읽는다</strong>. 새 DB 연결에서 처음 하는 KNN 검색은 인덱스 전체(276페이지, 약 4.5ms)를 읽었고, 같은 연결의 두 번째부터는 다른 지점이어도 13~15페이지(약 0.1ms)였다. 두 번 재현했다. PostGIS가 연결마다 처음 한 번 준비하는 내부 캐시 때문으로 보이지만 원인은 확인하지 않았다(추정). 앱은 커넥션 풀로 연결을 재사용하므로 연결마다 첫 요청 한 번만 해당하고, 이 규모에서는 약 5ms다. 이 절의 측정값은 모두 재사용 중인 연결의 값이다.</p>
<h3 id="89-동적-필터영업-중-구현했지만-꺼-둠-gradlew-storeopennowbenchmark">8.9 동적 필터(영업 중): 구현했지만 꺼 둠 (<code>./gradlew storeOpenNowBenchmark</code>)</h3>
<p>동적 필터는 당분간 제공하지 않는다. 설정 <code>store.search.open-now-filter-enabled</code>(기본 <code>false</code>)로 꺼 두었고, 요청에 <code>openNow=true</code>가 오면 <code>STORE400-4</code>로 거부한다. 조건을 조용히 빼면 영업 종료 매장이 &quot;영업 중&quot; 결과처럼 보이기 때문이다.</p>
<p><strong>왜 인덱스로 만들 수 없나.</strong> 부분 인덱스 조건에는 <code>now()</code> 같은 시각 함수도, 다른 테이블(<code>store_hours</code>)도 쓸 수 없다. 시각별 인덱스를 스케줄러로 교체하는 방식은 인덱스 하나 72~85ms로 빠르지만(제휴 규모, 트랜잭션 롤백 실측), 매시간 교체로는 10:30·19:30 같은 시각에 최대 59분 틀리고, 업무 조합 15개 × 시각만큼 인덱스가 늘어 쓰지 않는다.</p>
<p><strong>판단 방식.</strong> 요청 시각(서버 UTC 시계를 한국 시각으로 바꾼 값)의 요일·시각으로 <code>store_hours</code>를 조회한다.</p>
<ul>
<li><code>close_time &lt;= open_time</code>이면 다음 날 <code>close_time</code>까지 영업이다(18:00<del>02:00). 자정 이후는 전날 행도 본다. 00:00</del>00:00은 24시간이다</li>
<li>여는 시각은 포함, 닫는 시각은 제외한다. 휴무(<code>is_closed</code>), 행 없음, 시각 비어 있음은 영업 중이 아니다</li>
<li><code>day_of_week IN (오늘, 전날)</code>로 기본키 <code>(store_id, day_of_week)</code>에서 두 행만 읽는다</li>
</ul>
<p><strong>경로.</strong> 반경 안을 모두 확인하는 방식만 쓰면 낮에도 밀집 지역에서 수천 곳을 매번 확인한다. 그래서 두 단계로 나눈다.</p>
<ol>
<li>업무 조건(인덱스 있음)으로 가까운 후보를 KNN으로 꺼내며 영업 중·반경을 확인하고, 요청 개수를 채우면 바로 멈춘다. 후보는 요청 개수의 10배까지 본다. 그 안에서 채웠다면 더 가까운 매장은 모두 후보 안에 있었으므로 결과가 정확하다</li>
<li>못 채우면(밤, 휴무일) 반경 안에서 조건 맞는 매장을 모두 확인한다. 업무 조건이 있으면 그 조합의 부분 인덱스로 후보를 줄인다</li>
</ol>
<p>반경·영업 중 조건을 KNN과 같은 층에 두면 옵티마이저가 반경 안을 모두 모아 정렬하는 계획을 골랐다(서울시청 15:00, 17~20ms). 강제로 KNN을 쓰게 해도 반경 조건이 인덱스 조건이 아니라 필터로 붙어, 반경 안에 조건 맞는 매장이 적으면 인덱스를 끝까지 읽는다. 그래서 후보 층(LIMIT)과 확인 층을 나눴다.</p>
<p><strong>결과</strong> (제휴 규모 39,718곳, 가상 영업시간, 반경 10km, 5곳, 15회 중앙값 / 최댓값, ms). 가상 영업시간은 60% 10:00<del>21:00 매일, 30% 10:30</del>20:00 일요일 휴무, 7% 11:00<del>20:00, 2% 24시간, 1% 18:00</del>02:00이다. 두 방식의 결과는 모든 경우 같았다.</p>
<table>
<thead>
<tr>
<th>경우</th>
<th align="right">반경 안 조건 맞는 매장</th>
<th align="right">운영 경로</th>
<th align="right">반경 전체 확인만</th>
</tr>
</thead>
<tbody><tr>
<td>낮 15:00 · 서울시청</td>
<td align="right">5,026</td>
<td align="right">0.72 / 1.01</td>
<td align="right">12.18 / 24.79</td>
</tr>
<tr>
<td>낮 · 강남역 · 업무 4개</td>
<td align="right">1,698</td>
<td align="right">0.59 / 0.81</td>
<td align="right">4.21 / 4.38</td>
</tr>
<tr>
<td>낮 · 서울시청 · 유심</td>
<td align="right">3,768</td>
<td align="right">0.55 / 0.73</td>
<td align="right">8.60 / 9.01</td>
</tr>
<tr>
<td>여는 시각 직후 10:15 · 서울시청</td>
<td align="right">3,155</td>
<td align="right">0.50 / 0.59</td>
<td align="right">11.10 / 12.09</td>
</tr>
<tr>
<td>마감 무렵 20:30 · 서울시청</td>
<td align="right">3,203</td>
<td align="right">0.50 / 0.75</td>
<td align="right">12.67 / 14.39</td>
</tr>
<tr>
<td>일요일 낮 · 서울시청 · 유심</td>
<td align="right">2,630</td>
<td align="right">0.48 / 0.54</td>
<td align="right">8.26 / 8.83</td>
</tr>
<tr>
<td>낮 · 희박(강원 산간)</td>
<td align="right">13</td>
<td align="right">0.49 / 0.55</td>
<td align="right">0.36 / 0.40</td>
</tr>
<tr>
<td>낮 · 주변 매장 없음(서해)</td>
<td align="right">0</td>
<td align="right">0.83 / 0.89</td>
<td align="right">0.26 / 0.29</td>
</tr>
<tr>
<td>밤 23:00 · 서울시청</td>
<td align="right">134</td>
<td align="right">11.66 / 14.27</td>
<td align="right">10.05 / 10.29</td>
</tr>
<tr>
<td>새벽 05:00 · 서울시청</td>
<td align="right">86</td>
<td align="right">10.58 / 12.34</td>
<td align="right">9.98 / 10.39</td>
</tr>
<tr>
<td>새벽 05:00 · 서울시청 · 업무 4개</td>
<td align="right">37</td>
<td align="right">4.59 / 4.98</td>
<td align="right">4.11 / 4.28</td>
</tr>
<tr>
<td>새벽 05:00 · 희박</td>
<td align="right">0</td>
<td align="right">0.84 / 0.98</td>
<td align="right">0.25 / 0.30</td>
</tr>
<tr>
<td>전국 휴무 · 서울시청 (최악)</td>
<td align="right">0</td>
<td align="right">11.31 / 11.85</td>
<td align="right">10.89 / 11.86</td>
</tr>
<tr>
<td>전국 휴무 · 서울시청 · 업무 4개</td>
<td align="right">0</td>
<td align="right">4.89 / 5.74</td>
<td align="right">4.33 / 4.73</td>
</tr>
</tbody></table>
<ul>
<li>운영 경로는 서비스 전체(트랜잭션·변환 포함), 비교 방식은 저장소 호출만 잰 값이다. 운영 경로 쪽에 그 차이가 더 붙어 있다(따로 재지 않음)</li>
<li>낮(대부분 영업 중)은 반경 안 매장 수와 관계없이 1ms 안이다. 밤·휴무일·희박 지역은 후보 확인이 헛돌아 반경 전체 확인보다 0.4~1.6ms 느리지만, 최악도 약 12ms로 목표(p95 300ms)에 한참 못 미친다</li>
<li>가상 영업시간은 매장 ID로 나눈 분포라 실제 매장의 영업시간 분포와 다를 수 있다. 시간은 &quot;반경 안 매장 수&quot;와 &quot;후보 안 영업 중 비율&quot;로 정해지므로, 실제 데이터로 다시 재야 한다</li>
</ul>
<h2 id="9-확인이-필요한-것">9. 확인이 필요한 것</h2>
<table>
<thead>
<tr>
<th>항목</th>
<th>이유</th>
</tr>
</thead>
<tbody><tr>
<td>가상 분포와 실제 밀도</td>
<td>시간은 반경 안 매장 수로 정해진다(7.3). 실제 서울의 반경 10km 안 매장 수가 가상 분포보다 많으면 더 느리다</td>
</tr>
<tr>
<td>DB 쿼리 예산</td>
<td>7.3의 기준 계산에 쓸 예산(목표 300ms 중 DB 몫)을 팀이 정해야 한다</td>
</tr>
<tr>
<td>요청 분포 가정과 합격 기준</td>
<td>8.1의 필터 사용 비율·업무 개수·반경 비율과 8.2의 백분위 기준을 기획과 합의해야 한다</td>
</tr>
<tr>
<td>연결별 첫 KNN 검색</td>
<td>새 DB 연결의 첫 KNN 검색은 인덱스 전체를 읽는다(8.8, 원인 추정). 인덱스가 커지면 연결 생성 시 검색을 한 번 미리 실행하는 방법(<code>connectionInitSql</code>)을 측정해 본다</td>
</tr>
<tr>
<td>실제 매장 분포</td>
<td>11절은 합의한 규모(전국 최대 4만 곳, 반경 10km 안 최대 6천 곳)를 공공데이터 좌표로 만든 것이다. 실제 제휴 매장 데이터가 생기면 같은 절차로 다시 판정한다</td>
</tr>
<tr>
<td>정적 조건 추가</td>
<td>인덱스는 그대로다. <code>StoreTag</code>에 새 번호를 더하고, V11 이후 마이그레이션에서 <code>store_tags()</code>에 원천 테이블을 더하고 그 테이블에 같은 트리거를 건다. 쓴 번호는 바꾸지 않는다</td>
</tr>
<tr>
<td>RDS의 확장 설치</td>
<td>V15가 <code>postgis</code>, V16이 <code>intarray</code> 확장을 만든다. RDS에서는 마스터 계정으로 먼저 설치하기로 했다. 절차는 <code>docs/STORE_SEARCH_OPERATIONS.md</code> 1절</td>
</tr>
<tr>
<td>JIT 설정</td>
<td>짧은 조회에 JIT 컴파일이 붙어 최대 약 100ms가 더해졌다. RDS 파라미터 그룹의 <code>jit</code> 값 확인 필요</td>
</tr>
<tr>
<td>RDS의 PostGIS 버전과 권한</td>
<td>로컬은 3.6.4. Flyway 계정에 <code>CREATE EXTENSION</code> 권한이 있는지</td>
</tr>
<tr>
<td>영업 중 필터 켜기 전</td>
<td>공휴일·임시 휴무를 <code>store_hours</code>로 표현할 수 없다(요일 7행뿐). 영업시간 데이터 품질(빈 행 비율)과 함께 확인 후 <code>store.search.open-now-filter-enabled</code>를 켠다(8.9)</td>
</tr>
<tr>
<td>동시 처리량</td>
<td>모든 측정은 단건 쿼리다. 100만 곳에서 Haversine은 쿼리 하나에 병렬 워커 3개를 쓴다</td>
</tr>
</tbody></table>
<h2 id="10-재현-절차">10. 재현 절차</h2>
<p>측정 도구는 저장소에 없다. 아래 명령은 도구를 되돌려 놓았을 때(벤치마크 소스를 <code>src/benchmark</code>에, <code>build.gradle</code>에 벤치마크 태스크를 추가) 쓰는 명령이다. 도구와 측정 결과(JSON)는 담당자가 로컬에 보관하고, 필요하면 공유한다.</p>
<pre><code class="language-bash">docker compose up -d --build   # pgvector + PostGIS 이미지

# 운영 코드 실측 (7절). 결과: build/benchmark/store-search.json
./gradlew storeBenchmark

# 요청 분포 판정 (8절). 공공데이터 CSV는 직접 받아 저장소 밖 폴더에 둔다
#   https://www.data.go.kr/data/15083033/fileData.do (회원가입 후 다운로드, 시도별 CSV 약 1.5GB)
createdb -h localhost -U telme telme_workload   # 또는 psql로 CREATE DATABASE
POSTGRES_DB=telme_workload ./gradlew storeWorkloadLoad -PworkloadCsvDir=&lt;시도별 CSV 폴더&gt;   # 한 번만. 다시 넣으려면 -PworkloadForce=true
POSTGRES_DB=telme_workload ./gradlew storeWorkloadBenchmark   # 결과: build/benchmark/workload-store-search.json

# 제휴 매장 규모 판정 (8.8). 실제 좌표의 1.44% 표본
POSTGRES_DB=telme_workload_partner ./gradlew storeWorkloadLoad -PworkloadCsvDir=&lt;시도별 CSV 폴더&gt; -PworkloadSampleRate=0.0144
POSTGRES_DB=telme_workload_partner ./gradlew storeWorkloadBenchmark

# 최종 판정 (11절). 적재된 telme_workload(277만 곳)에서 규모별 DB를 만든다
for n in 150 2000 40000; do
  createdb -h localhost -U telme telme_workload_s$n
  POSTGRES_DB=telme_workload_s$n ./gradlew storeScaleLoad -PscaleStores=$n
  POSTGRES_DB=telme_workload_s$n ./gradlew storeScaleBenchmark      # build/benchmark/scale-&lt;DB&gt;.json
  POSTGRES_DB=telme_workload_s$n ./gradlew storeOpenNowBenchmark    # build/benchmark/open-now-&lt;DB&gt;.json
  POSTGRES_DB=telme_workload_s$n ./gradlew storeWorkloadBenchmark
done

# 정확도만 (DB 불필요)
python3 scripts/measure_store_nearby.py --accuracy-only

# 쿼리 실측. 측정용 테이블을 트랜잭션 안에서 만들고 ROLLBACK 하므로 DB에 흔적이 남지 않는다
for round in 1 2 3; do
  python3 scripts/measure_store_nearby.py --postgis --sizes 150,2000,10000,100000,1000000 \
    &gt; .measure/store-nearby-postgis-round$round.md
done</code></pre>
<ul>
<li><code>measure_store_nearby.py</code> 한 회차에 약 4분 40초, <code>storeBenchmark</code>는 약 3분이 걸린다</li>
<li>Podman만 설치돼 있으면 <code>--runtime podman</code></li>
<li>측정 중 <code>CREATE EXTENSION</code>을 쓰므로 슈퍼유저 권한이 필요하다. 로컬 컨테이너 전용이며 RDS 등 공용 DB에서는 실행하지 않는다</li>
<li><code>.measure/</code>는 재생성 가능한 원시 결과라 커밋 제외(<code>.gitignore</code> 참고)</li>
</ul>
<h2 id="11-최종-결정과-근거-필터-없음-knn-·-정적-조건-태그-인덱스-knn-·-동적-조건-후보-먼저">11. 최종 결정과 근거: 필터 없음 KNN · 정적 조건 태그 인덱스 KNN · 동적 조건 후보 먼저</h2>
<h3 id="111-전제">11.1 전제</h3>
<table>
<thead>
<tr>
<th>항목</th>
<th>값</th>
<th>근거</th>
</tr>
</thead>
<tbody><tr>
<td>전국 매장 수</td>
<td>150(우리 매장) / 2,000(U+ 매장) / 40,000(제휴 확장)</td>
<td>기획 합의. 40,000을 넘지 않는다</td>
</tr>
<tr>
<td>가장 밀집한 곳 반경 10km 안</td>
<td>최대 6,000곳(전체의 15%)</td>
<td>기획 합의. 측정 DB는 서울시청 반경 10km 안에 15%를 둔다(150곳 23, 2,000곳 300, 40,000곳 6,000)</td>
</tr>
<tr>
<td>반경 상한</td>
<td>10km</td>
<td>6.2절. 지도 축척이 작으면 더 작다</td>
</tr>
<tr>
<td>정적 조건</td>
<td>업무 4종 + 앞으로 늘어날 매장 속성</td>
<td>측정에서는 가상 속성 30종(보유 90%~0.1%)과 극단용 태그를 더했다</td>
</tr>
<tr>
<td>동적 조건</td>
<td>영업 중</td>
<td>구현했지만 꺼 둠(8.9)</td>
</tr>
<tr>
<td>목표</td>
<td>p50 100ms, p95 300ms, p99 1초(제안값, 8.2)</td>
<td>쿼리 단위</td>
</tr>
</tbody></table>
<p>측정 DB는 공공데이터 277만 곳의 실제 좌표를 md5 순서로 뽑아 만든다(<code>storeScaleLoad</code>). 작은 규모가 큰 규모의 부분집합이다. 환경은 4.1절과 같다(Apple M4, Podman, PostgreSQL 16.14, PostGIS 3.6.4).</p>
<h3 id="112-여기까지-온-과정">11.2 여기까지 온 과정</h3>
<table>
<thead>
<tr>
<th>단계</th>
<th>방식</th>
<th>결과</th>
<th>버린 이유</th>
</tr>
</thead>
<tbody><tr>
<td>거리 계산</td>
<td>Haversine / earthdistance / PostGIS</td>
<td>100만 곳: Haversine 92ms, earthdistance 1,133ms, PostGIS KNN 0.31ms(4.2)</td>
<td>PostGIS KNN만 규모와 무관</td>
</tr>
<tr>
<td>필터 1</td>
<td>반경 먼저 + 업무 <code>EXISTS</code></td>
<td>실제 277만 곳 p95 395ms, 8스레드 1,421ms(8.7)</td>
<td>반경 안 매장 수에 비례</td>
</tr>
<tr>
<td>필터 2</td>
<td>업무 조합별 부분 인덱스 15개(검토안 2)</td>
<td>4만 곳 엣지케이스 최대 1.62ms(8.8)</td>
<td>조건 종류가 늘면 인덱스가 2배씩(10종 1,023개), 15개만으로 50MB</td>
</tr>
<tr>
<td>필터 3</td>
<td>영업 매장 인덱스 <code>INCLUDE (service_mask)</code></td>
<td>조건이 테이블 행을 읽은 뒤 적용되는 필터로 붙어, 조건 맞는 매장이 없으면 4만 곳을 모두 읽음. 최악 23ms로 INCLUDE 없는 것과 같음</td>
<td>인덱스 안에서 거르지 못함(PostgreSQL 16)</td>
</tr>
<tr>
<td><strong>최종</strong></td>
<td><strong>태그 배열 + <code>(geog, tags)</code> 다중 컬럼 GiST 1개(V16)</strong></td>
<td>11.3</td>
<td>-</td>
</tr>
</tbody></table>
<p>INCLUDE와 다중 컬럼 GiST의 차이는 실행 계획에서 조건이 붙는 자리다. INCLUDE는 <code>Filter</code>(테이블 행을 읽은 뒤)이고, 다중 컬럼 GiST는 <code>Index Cond</code>(인덱스 안)다. 게다가 GiST 트리의 중간 칸마다 아래 매장 태그의 합집합이 있어, 조건 맞는 매장이 없는 칸은 통째로 건너뛴다.</p>
<h3 id="113-필터-없음-·-정적-조건-규모별-극단-케이스-gradlew-storescalebenchmark">11.3 필터 없음 · 정적 조건: 규모별 극단 케이스 (<code>./gradlew storeScaleBenchmark</code>)</h3>
<p>5곳 요청, 반경 10km(지도 확대 케이스만 1km), 워밍업 5회 후 30회, <strong>중앙값 / 최댓값(ms)</strong>. 업무 케이스와 필터 없음은 운영 <code>StoreSearchService</code> 전체를, 가상 속성 케이스는 서비스가 호출하는 저장소 메서드를 쟀다. 모든 필터 케이스에서 반경 먼저 방식과 결과가 같은지 확인했다.</p>
<table>
<thead>
<tr>
<th>구분</th>
<th>경우</th>
<th align="right">150곳</th>
<th align="right">2,000곳</th>
<th align="right">40,000곳</th>
<th align="right">40,000곳 반경 안 조건 맞는 매장 / 전국</th>
</tr>
</thead>
<tbody><tr>
<td>필터 없음</td>
<td>가장 밀집(서울시청)</td>
<td align="right">0.71 / 1.03</td>
<td align="right">0.73 / 0.78</td>
<td align="right">0.88 / 1.22</td>
<td align="right">6,000 / 40,000</td>
</tr>
<tr>
<td>필터 없음</td>
<td>밀집(강남역)</td>
<td align="right">0.65 / 0.80</td>
<td align="right">0.73 / 0.99</td>
<td align="right">0.80 / 0.97</td>
<td align="right">4,982 / 40,000</td>
</tr>
<tr>
<td>필터 없음</td>
<td>광역시(부산 서면)</td>
<td align="right">0.63 / 0.72</td>
<td align="right">0.66 / 0.83</td>
<td align="right">0.73 / 0.95</td>
<td align="right">1,841 / 40,000</td>
</tr>
<tr>
<td>필터 없음</td>
<td>희박(강원 산간)</td>
<td align="right">0.58 / 0.90</td>
<td align="right">0.60 / 0.92</td>
<td align="right">0.59 / 1.00</td>
<td align="right">16 / 40,000</td>
</tr>
<tr>
<td>필터 없음</td>
<td>주변에 매장 없음(서해)</td>
<td align="right">0.61 / 0.72</td>
<td align="right">0.65 / 0.97</td>
<td align="right">0.97 / 1.24</td>
<td align="right">0 / 40,000</td>
</tr>
<tr>
<td>필터 없음</td>
<td>국내 끝자락(독도)</td>
<td align="right">0.59 / 0.75</td>
<td align="right">0.62 / 0.73</td>
<td align="right">0.60 / 0.90</td>
<td align="right">0 / 40,000</td>
</tr>
<tr>
<td>필터 없음</td>
<td>서비스 지역 밖(뉴욕)</td>
<td align="right">0.04 / 0.07</td>
<td align="right">0.04 / 0.07</td>
<td align="right">0.04 / 0.07</td>
<td align="right">0 / 40,000</td>
</tr>
<tr>
<td>정적 · 업무</td>
<td>업무 1개 · 가장 밀집</td>
<td align="right">0.50 / 0.68</td>
<td align="right">0.63 / 4.47</td>
<td align="right">0.69 / 0.83</td>
<td align="right">4,464 / 29,952</td>
</tr>
<tr>
<td>정적 · 업무</td>
<td>업무 2개 · 가장 밀집</td>
<td align="right">0.47 / 0.67</td>
<td align="right">0.57 / 0.68</td>
<td align="right">0.70 / 0.95</td>
<td align="right">3,455 / 23,167</td>
</tr>
<tr>
<td>정적 · 업무</td>
<td>업무 4개 · 가장 밀집</td>
<td align="right">0.47 / 0.63</td>
<td align="right">0.57 / 0.72</td>
<td align="right">0.80 / 0.94</td>
<td align="right">2,311 / 15,971</td>
</tr>
<tr>
<td>정적 · 업무</td>
<td>업무 4개 · 밀집(강남역)</td>
<td align="right">0.48 / 0.74</td>
<td align="right">0.56 / 0.68</td>
<td align="right">0.79 / 0.99</td>
<td align="right">1,951 / 15,971</td>
</tr>
<tr>
<td>정적 · 업무</td>
<td>업무 1개 · 지도 확대 1km</td>
<td align="right">0.44 / 0.55</td>
<td align="right">0.50 / 0.62</td>
<td align="right">0.66 / 0.80</td>
<td align="right">158 / 29,952</td>
</tr>
<tr>
<td>정적 · 업무</td>
<td>업무 4개 · 희박(강원 산간)</td>
<td align="right">0.45 / 0.58</td>
<td align="right">0.51 / 0.66</td>
<td align="right">0.61 / 0.73</td>
<td align="right">6 / 15,971</td>
</tr>
<tr>
<td>정적 · 업무</td>
<td>업무 1개 · 반경 안 매장 없음(서해)</td>
<td align="right">0.43 / 0.47</td>
<td align="right">0.52 / 0.84</td>
<td align="right">0.91 / 0.99</td>
<td align="right">0 / 29,952</td>
</tr>
<tr>
<td>정적 · 업무</td>
<td>업무 4개 · 국내 끝자락(독도)</td>
<td align="right">0.44 / 0.74</td>
<td align="right">0.57 / 0.92</td>
<td align="right">0.57 / 0.92</td>
<td align="right">0 / 15,971</td>
</tr>
<tr>
<td>정적 · 업무</td>
<td>업무 1개 · 서비스 지역 밖(뉴욕)</td>
<td align="right">0.02 / 0.03</td>
<td align="right">0.02 / 0.09</td>
<td align="right">0.02 / 0.02</td>
<td align="right">0 / 29,952</td>
</tr>
<tr>
<td>정적 · 늘어난 조건</td>
<td>속성 1개 · 흔함(90%)</td>
<td align="right">0.26 / 0.39</td>
<td align="right">0.27 / 0.43</td>
<td align="right">0.41 / 0.48</td>
<td align="right">5,440 / 35,966</td>
</tr>
<tr>
<td>정적 · 늘어난 조건</td>
<td>속성 3개 · 흔함(90·80·70%)</td>
<td align="right">0.27 / 0.38</td>
<td align="right">0.25 / 0.33</td>
<td align="right">0.44 / 0.54</td>
<td align="right">3,092 / 20,202</td>
</tr>
<tr>
<td>정적 · 늘어난 조건</td>
<td>조건 10개 동시(업무 4 + 속성 6)</td>
<td align="right">0.24 / 0.37</td>
<td align="right">0.33 / 0.42</td>
<td align="right">0.59 / 0.66</td>
<td align="right">141 / 987</td>
</tr>
<tr>
<td>정적 · 늘어난 조건</td>
<td>드문 속성(1%)</td>
<td align="right">0.20 / 0.30</td>
<td align="right">0.23 / 0.37</td>
<td align="right">0.42 / 0.49</td>
<td align="right">50 / 393</td>
</tr>
<tr>
<td>정적 · 늘어난 조건</td>
<td>아주 드문 속성(0.1%)</td>
<td align="right">0.16 / 0.27</td>
<td align="right">0.19 / 0.28</td>
<td align="right">0.38 / 0.47</td>
<td align="right">10 / 50</td>
</tr>
<tr>
<td>정적 · 늘어난 조건</td>
<td>드문 조합(20%·10%·5%)</td>
<td align="right">0.19 / 0.30</td>
<td align="right">0.46 / 0.55</td>
<td align="right">1.96 / 2.15</td>
<td align="right">3 / 41</td>
</tr>
<tr>
<td>정적 · 극단</td>
<td>주변 전부 탈락(시청 10km 안 0곳, 밖은 흔함)</td>
<td align="right">0.25 / 0.38</td>
<td align="right">0.35 / 0.43</td>
<td align="right">1.97 / 2.10</td>
<td align="right">0 / 17,122</td>
</tr>
<tr>
<td>정적 · 극단</td>
<td>전국에 10곳뿐</td>
<td align="right">0.28 / 0.71</td>
<td align="right">0.25 / 0.33</td>
<td align="right">0.29 / 0.40</td>
<td align="right">2 / 10</td>
</tr>
<tr>
<td>정적 · 극단</td>
<td>통과율 100%</td>
<td align="right">0.27 / 0.36</td>
<td align="right">0.27 / 0.34</td>
<td align="right">0.42 / 0.58</td>
<td align="right">6,000 / 40,000</td>
</tr>
<tr>
<td>정적 · 극단</td>
<td>불가능한 조합(각 50%, 동시 보유 0곳)</td>
<td align="right">0.24 / 0.36</td>
<td align="right">0.38 / 0.46</td>
<td align="right">3.59 / 4.14</td>
<td align="right">0 / 0</td>
</tr>
<tr>
<td>정적 · 극단</td>
<td>불가능한 조합 + 업무 4개</td>
<td align="right">0.18 / 0.42</td>
<td align="right">0.38 / 0.47</td>
<td align="right">3.73 / 4.04</td>
<td align="right">0 / 0</td>
</tr>
<tr>
<td>정적 · 극단</td>
<td>불가능한 조합 · 희박(강원 산간)</td>
<td align="right">0.29 / 0.58</td>
<td align="right">0.38 / 0.41</td>
<td align="right">3.70 / 4.26</td>
<td align="right">0 / 0</td>
</tr>
</tbody></table>
<ul>
<li>40,000곳의 가장 느린 값은 <strong>불가능한 조합 4.26ms</strong>다. 태그 하나하나는 흔한데 그 조합을 가진 매장이 없으면 건너뛸 칸이 없어 태그 인덱스를 끝까지 읽는다(테이블은 읽지 않음). 매장 수가 4만 곳을 넘지 않으므로 이 값이 정적 조건의 상한이다</li>
<li>조건을 10개 동시에 골라도 0.59ms다. 정적 조건 종류가 늘어도 인덱스는 하나이고 시간은 거의 그대로다</li>
<li>150곳·2,000곳은 모든 케이스가 1ms 안팎이다(2,000곳 업무 1개의 최댓값 4.47ms는 30회 중 한 번 튄 값이고 중앙값은 0.63ms)</li>
</ul>
<p><strong>KNN 대 반경 먼저 (40,000곳, 같은 태그 인덱스, 중앙값 / 최댓값 ms)</strong></p>
<table>
<thead>
<tr>
<th>경우</th>
<th align="right">운영 경로(태그 인덱스 KNN)</th>
<th align="right">반경 먼저(같은 인덱스)</th>
</tr>
</thead>
<tbody><tr>
<td>업무 1개 · 가장 밀집</td>
<td align="right">0.69 / 0.83</td>
<td align="right">4.75 / 8.69</td>
</tr>
<tr>
<td>업무 2개 · 가장 밀집</td>
<td align="right">0.70 / 0.95</td>
<td align="right">4.08 / 8.10</td>
</tr>
<tr>
<td>업무 4개 · 가장 밀집</td>
<td align="right">0.80 / 0.94</td>
<td align="right">3.09 / 7.41</td>
</tr>
<tr>
<td>업무 4개 · 밀집(강남역)</td>
<td align="right">0.79 / 0.99</td>
<td align="right">3.12 / 3.54</td>
</tr>
<tr>
<td>업무 1개 · 지도 확대 1km</td>
<td align="right">0.66 / 0.80</td>
<td align="right">0.47 / 0.58</td>
</tr>
<tr>
<td>업무 4개 · 희박(강원 산간)</td>
<td align="right">0.61 / 0.73</td>
<td align="right">0.22 / 0.31</td>
</tr>
<tr>
<td>업무 1개 · 반경 안 매장 없음(서해)</td>
<td align="right">0.91 / 0.99</td>
<td align="right">0.18 / 0.23</td>
</tr>
<tr>
<td>업무 4개 · 국내 끝자락(독도)</td>
<td align="right">0.57 / 0.92</td>
<td align="right">0.18 / 0.23</td>
</tr>
<tr>
<td>속성 1개 · 흔함(90%)</td>
<td align="right">0.41 / 0.48</td>
<td align="right">5.65 / 9.07</td>
</tr>
<tr>
<td>속성 3개 · 흔함(90·80·70%)</td>
<td align="right">0.44 / 0.54</td>
<td align="right">3.78 / 6.91</td>
</tr>
<tr>
<td>조건 10개 동시(업무 4 + 속성 6)</td>
<td align="right">0.59 / 0.66</td>
<td align="right">1.35 / 2.07</td>
</tr>
<tr>
<td>드문 속성(1%)</td>
<td align="right">0.42 / 0.49</td>
<td align="right">0.53 / 1.31</td>
</tr>
<tr>
<td>아주 드문 속성(0.1%)</td>
<td align="right">0.38 / 0.47</td>
<td align="right">0.30 / 1.08</td>
</tr>
<tr>
<td>드문 조합(20%·10%·5%)</td>
<td align="right">1.96 / 2.15</td>
<td align="right">1.05 / 1.69</td>
</tr>
<tr>
<td>주변 전부 탈락(시청 10km 안 0곳, 밖은 흔함)</td>
<td align="right">1.97 / 2.10</td>
<td align="right">1.26 / 8.16</td>
</tr>
<tr>
<td>전국에 10곳뿐</td>
<td align="right">0.29 / 0.40</td>
<td align="right">0.20 / 1.06</td>
</tr>
<tr>
<td>통과율 100%</td>
<td align="right">0.42 / 0.58</td>
<td align="right">6.38 / 26.55</td>
</tr>
<tr>
<td>불가능한 조합(각 50%, 동시 보유 0곳)</td>
<td align="right">3.59 / 4.14</td>
<td align="right">1.10 / 7.37</td>
</tr>
<tr>
<td>불가능한 조합 + 업무 4개</td>
<td align="right">3.73 / 4.04</td>
<td align="right">1.14 / 1.90</td>
</tr>
<tr>
<td>불가능한 조합 · 희박(강원 산간)</td>
<td align="right">3.70 / 4.26</td>
<td align="right">0.19 / 0.24</td>
</tr>
</tbody></table>
<p>반경 먼저는 주변에 매장이 적을 때 조금 빠르지만(0.2ms 대 0.6~0.9ms), 요청이 몰리는 밀집 지역에서 반경 안 매장 수만큼 느려진다(통과율 100% 최대 26.55ms). KNN은 어느 경우도 4.3ms를 넘지 않아 KNN 하나로 간다. 업무 케이스의 운영 경로는 서비스 전체(트랜잭션·변환 포함), 비교 방식은 저장소 호출만 잰 값이다.</p>
<h3 id="114-인덱스-크기">11.4 인덱스 크기</h3>
<table>
<thead>
<tr>
<th>규모</th>
<th align="right">테이블</th>
<th align="right">영업 매장 인덱스(V15, 필터 없음)</th>
<th align="right">태그 인덱스(V16, 정적 조건)</th>
</tr>
</thead>
<tbody><tr>
<td>150곳</td>
<td align="right">104KB</td>
<td align="right">8KB</td>
<td align="right">40KB</td>
</tr>
<tr>
<td>2,000곳</td>
<td align="right">1.3MB</td>
<td align="right">168KB</td>
<td align="right">384KB</td>
</tr>
<tr>
<td>40,000곳</td>
<td align="right">26MB</td>
<td align="right">3.0MB</td>
<td align="right">7.9MB</td>
</tr>
</tbody></table>
<p>검토안 2의 조합 인덱스 15개는 제휴 규모에서 50MB였다. 측정 DB의 태그는 가상 속성 30종 포함 매장당 평균 10.8개다.</p>
<h3 id="115-요청-분포-gradlew-storeworkloadbenchmark">11.5 요청 분포 (<code>./gradlew storeWorkloadBenchmark</code>)</h3>
<p>8.1절 가정(필터 50%, 업무 개수 1~4개 70·20·7·3%, 반경 10km 40%)으로 2,000건, 단위 ms.</p>
<table>
<thead>
<tr>
<th>규모</th>
<th align="right">동시 요청</th>
<th align="right">p50</th>
<th align="right">p95</th>
<th align="right">p99</th>
<th align="right">최댓값</th>
<th align="right">처리량(건/초)</th>
<th align="right">300ms 초과</th>
</tr>
</thead>
<tbody><tr>
<td>150곳</td>
<td align="right">1</td>
<td align="right">0.44</td>
<td align="right">0.58</td>
<td align="right">0.73</td>
<td align="right">2.28</td>
<td align="right">2,205</td>
<td align="right">0</td>
</tr>
<tr>
<td>150곳</td>
<td align="right">8</td>
<td align="right">1.13</td>
<td align="right">1.80</td>
<td align="right">3.43</td>
<td align="right">33.55</td>
<td align="right">6,195</td>
<td align="right">0</td>
</tr>
<tr>
<td>2,000곳</td>
<td align="right">1</td>
<td align="right">0.46</td>
<td align="right">0.62</td>
<td align="right">0.78</td>
<td align="right">1.30</td>
<td align="right">2,047</td>
<td align="right">0</td>
</tr>
<tr>
<td>2,000곳</td>
<td align="right">8</td>
<td align="right">1.12</td>
<td align="right">1.84</td>
<td align="right">3.59</td>
<td align="right">30.08</td>
<td align="right">6,231</td>
<td align="right">0</td>
</tr>
<tr>
<td>40,000곳</td>
<td align="right">1</td>
<td align="right">0.58</td>
<td align="right">0.84</td>
<td align="right">1.25</td>
<td align="right">4.90</td>
<td align="right">1,625</td>
<td align="right">0</td>
</tr>
<tr>
<td>40,000곳</td>
<td align="right">8</td>
<td align="right">1.45</td>
<td align="right">2.56</td>
<td align="right">3.88</td>
<td align="right">30.42</td>
<td align="right">4,869</td>
<td align="right">0</td>
</tr>
</tbody></table>
<p>8스레드 최댓값 30ms대는 세 규모에서 비슷해, 쿼리보다 동시 실행(커넥션·JVM) 쪽 값으로 보인다(추정).</p>
<h3 id="116-동적-조건영업-중-후보-먼저-→-모자라면-반경-전체-gradlew-storeopennowbenchmark">11.6 동적 조건(영업 중): 후보 먼저 → 모자라면 반경 전체 (<code>./gradlew storeOpenNowBenchmark</code>)</h3>
<p>8.9절의 방식을 규모별 DB에서 다시 쟀다. 가상 영업시간 분포는 8.9절과 같다(매장 ID 해시로 나눔). <strong>중앙값 / 최댓값(ms)</strong>. 모든 케이스에서 두 방식의 결과가 같았다.</p>
<table>
<thead>
<tr>
<th>경우</th>
<th align="right">150곳</th>
<th align="right">2,000곳</th>
<th align="right">40,000곳</th>
<th align="right">40,000곳 반경 전체 확인만</th>
<th align="right">40,000곳 반경 안 조건 맞는 매장</th>
</tr>
</thead>
<tbody><tr>
<td>낮 · 가장 밀집(서울시청)</td>
<td align="right">0.59 / 0.69</td>
<td align="right">0.56 / 0.68</td>
<td align="right">0.68 / 0.84</td>
<td align="right">15.81 / 19.96</td>
<td align="right">5,926</td>
</tr>
<tr>
<td>낮 · 밀집(강남역) · 업무 4개</td>
<td align="right">0.52 / 0.69</td>
<td align="right">0.52 / 0.70</td>
<td align="right">0.66 / 0.91</td>
<td align="right">7.89 / 13.37</td>
<td align="right">1,933</td>
</tr>
<tr>
<td>낮 · 가장 밀집 · 유심</td>
<td align="right">0.53 / 0.63</td>
<td align="right">0.49 / 0.56</td>
<td align="right">0.57 / 0.67</td>
<td align="right">13.82 / 14.92</td>
<td align="right">4,410</td>
</tr>
<tr>
<td>낮 · 희박(강원 산간)</td>
<td align="right">0.68 / 0.82</td>
<td align="right">0.75 / 0.82</td>
<td align="right">0.45 / 0.50</td>
<td align="right">0.36 / 0.38</td>
<td align="right">16</td>
</tr>
<tr>
<td>낮 · 주변에 매장 없음(서해)</td>
<td align="right">0.66 / 0.73</td>
<td align="right">0.72 / 0.83</td>
<td align="right">0.85 / 0.90</td>
<td align="right">0.26 / 0.31</td>
<td align="right">0</td>
</tr>
<tr>
<td>여는 시각 직후(10:15) · 가장 밀집</td>
<td align="right">0.48 / 0.54</td>
<td align="right">0.42 / 0.66</td>
<td align="right">0.49 / 0.63</td>
<td align="right">15.59 / 18.40</td>
<td align="right">3,728</td>
</tr>
<tr>
<td>마감 무렵(20:30) · 가장 밀집</td>
<td align="right">0.45 / 0.58</td>
<td align="right">0.42 / 0.47</td>
<td align="right">0.55 / 0.90</td>
<td align="right">16.26 / 22.37</td>
<td align="right">3,802</td>
</tr>
<tr>
<td>일요일 낮 · 가장 밀집 · 유심</td>
<td align="right">0.45 / 0.50</td>
<td align="right">0.44 / 0.52</td>
<td align="right">0.51 / 0.70</td>
<td align="right">11.58 / 13.08</td>
<td align="right">3,103</td>
</tr>
<tr>
<td>밤(23:00) · 가장 밀집</td>
<td align="right">0.73 / 0.77</td>
<td align="right">1.70 / 1.80</td>
<td align="right">15.76 / 17.49</td>
<td align="right">13.69 / 16.06</td>
<td align="right">191</td>
</tr>
<tr>
<td>새벽(05:00) · 가장 밀집</td>
<td align="right">0.70 / 0.73</td>
<td align="right">1.67 / 1.97</td>
<td align="right">14.80 / 17.62</td>
<td align="right">14.28 / 17.95</td>
<td align="right">117</td>
</tr>
<tr>
<td>새벽(05:00) · 가장 밀집 · 업무 4개</td>
<td align="right">0.66 / 0.70</td>
<td align="right">1.15 / 1.24</td>
<td align="right">6.95 / 7.36</td>
<td align="right">6.53 / 7.59</td>
<td align="right">41</td>
</tr>
<tr>
<td>새벽(05:00) · 희박(강원 산간)</td>
<td align="right">0.54 / 0.61</td>
<td align="right">0.58 / 0.64</td>
<td align="right">0.68 / 0.78</td>
<td align="right">0.26 / 0.31</td>
<td align="right">0</td>
</tr>
<tr>
<td>전국 휴무 · 가장 밀집</td>
<td align="right">0.62 / 0.66</td>
<td align="right">1.75 / 1.92</td>
<td align="right">19.13 / 20.93</td>
<td align="right">16.39 / 17.80</td>
<td align="right">0</td>
</tr>
<tr>
<td>전국 휴무 · 가장 밀집 · 업무 4개</td>
<td align="right">0.62 / 0.65</td>
<td align="right">1.14 / 1.31</td>
<td align="right">8.12 / 10.40</td>
<td align="right">7.21 / 8.50</td>
<td align="right">0</td>
</tr>
</tbody></table>
<ul>
<li>낮(대부분 영업 중)은 반경 안 매장 수와 관계없이 1ms 안이다. 반경 전체 확인만 하면 같은 경우 12~20ms다</li>
<li>밤·휴무는 후보를 다 봐도 못 채워 반경 전체 확인까지 간다. 40,000곳 최악은 전국 휴무 최대 20.93ms로, 반경 안 6,000곳을 모두 확인하는 값이다. 반경 상한 10km·6,000곳이 이 값의 상한이다</li>
<li>정적 조건과 함께 쓰면 반경 전체 확인도 태그 인덱스가 반경과 태그를 함께 걸러 줄어든다(업무 4개 최대 10.40ms)</li>
</ul>
<h3 id="117-측정에서-찾아-고친-문제">11.7 측정에서 찾아 고친 문제</h3>
<ul>
<li><strong>같은 좌표 매장의 경계 동점</strong>: 공공데이터에는 같은 건물(같은 좌표)의 매장이 많다. KNN 안쪽 정렬은 거리 하나라(ID를 더하면 KNN이 꺼진다, 4.2절) 5번째 자리에서 동점이면 어느 매장이 들어갈지 정해지지 않았다. 4만 곳 벤치마크의 결과 비교에서 발견했다. KNN으로 5번째 거리만 구하고, 그 거리(+1cm) 안의 매장을 같은 인덱스로 다시 모아 (거리, ID) 순으로 자르도록 바꿨다. 추가 비용은 0.1ms 안팎이다</li>
<li><strong>벤치마크의 가상 영업시간 치우침</strong>: 매장 ID 산술식으로 영업시간을 나눴더니 적재기의 ID 배치 규칙과 맞물려 반경 안 23시 영업 비율이 설계(3%)가 아닌 20%가 됐다. 해시로 바꿨다</li>
</ul>
