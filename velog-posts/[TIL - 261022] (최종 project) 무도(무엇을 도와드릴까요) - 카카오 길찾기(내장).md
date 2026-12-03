# [TIL - 261022] (최종 project) 무도(무엇을 도와드릴까요) - 카카오 길찾기(내장)

- Link: https://velog.io/@jungchoi1/TIL-261022-%EC%B5%9C%EC%A2%85-project-%EB%AC%B4%EB%8F%84%EB%AC%B4%EC%97%87%EC%9D%84-%EB%8F%84%EC%99%80%EB%93%9C%EB%A6%B4%EA%B9%8C%EC%9A%94-%EC%B9%B4%EC%B9%B4%EC%98%A4-%EA%B8%B8%EC%B0%BE%EA%B8%B0%EB%82%B4%EC%9E%A5
- Published: Thu, 22 Oct 2026 12:26:58 GMT

<ul>
<li>경로 캐시(위/경도 반올림해서 비슷한값은 재사용)은 서버에 캐시할경우 카카오 API 정책위반, 따라서 프론트에서 캐시를 사용하도록 넘김(백에선 일단 매번 호출하는 방향으로 결정)</li>
</ul>
