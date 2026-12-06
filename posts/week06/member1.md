---
week: 6
chapters: [5]
nickname: seonggg
---

# 5장

친절한SQL튜닝 5.1-5.4

## 소트 연산
### 소트 수행 과정
소트는 기본적으로 PGA에 할당한 Sort Area에서 수행. 그 이상의 공간이 필요하면 디스크 Temp 테이블스페이스 활용.
처리할 데이터가 많아지면 디스크 I/O 발생하여 성능이 나빠짐.
또한, 부분범위 처리를 불가능하게 하여 OLTP 환경에서 성능을 저하시키니도 함.

- 메모리 소트(Internal Sort)
	전체 데이터 정렬 작업을 메모리 내에서 완료
- 디스크 소트(External Sort)
	할당받은 Sort Area 내에서 다 정렬하지 못해 디스크 공간까지 사용
    - SGA에서 데이터를 읽어 PGA에 적재
    -> PGA의 Sort Area가 부족해지면 현재까지 읽은 데이터를 정렬
    -> 정렬된 데이터를 Temp Tablespace에 임시 세그먼트를 만들어 저장
    -> PGA 작업 공간을 재사용하여 다음 데이터를 읽고 정렬
    -> 든 데이터를 처리할 때까지 반복
    - Sort Run=디스크에 기록된 각각의 정렬된 중간 데이터 집합
    - Run Merge=정렬된 여러 집합(Sort Run)을 하나의 정렬된 집합으로 합치는 과정
### 소트 오퍼레이션
#### Sort Aggregate
전체 로우를 대상으로 집계 수행할 때 발생
실제 데이터를 정렬하지는 않으며, Sort Area를 사용한다는 의미로 사용
#### Sort Order By
데이터를 정렬할 때 발생
#### Sort Group By
그룹별 집계를 수행할 때 발생
실제 결과의 정렬을 의미하지는 않으니, 정렬된 그룹핑 결과를 얻기 위해서는 'Order By' 명시 필요
그룹 개수가 많지 않다면 레코드가 많아도 Temp 테이블스페이스를 쓰지 않음.
#### Sort Unique
데이터를 정렬하면서 중복된 값을 제거
- Distinct
	오라클 10gR2부터는 Hash Unique 방식 사용
    - Hash Unique: 해시 테이블 이용해 중복 제거
- UNION: 결과 합친 후 중복 제거
- INTERSECT/MINUS: 교집합/차집합
- 서브쿼리 Unnesting(옵티마이저가 서브쿼리를 풀어 일반 조인문으로 변환하는 것): 조인 대상 중복 제거
	PK/Unique 제약 또는 Unique 인덱스를 통해 서브쿼리 유일성 보장되면 오퍼레이션 생략
- Sort Join: 소트 머지 조인 수행
- Winidow Sort: 윈도우 함수(분석 함수) 수행

### 소트가 발생하지 않도록 하기
#### Union vs. Union All
union all은 중복 확인하지 않고 단순 결합하므로 소트 작업 미수행
따라서, union all 사용은 권장. 단, 데이터 중복이 없는지 확인 필수.
#### Exists 활용
Distinct는 중복 제거를 위해 전체 데이터를 모두 읽기 때문에 부분범위 처리 불가
Exists는 조건에 일치하는 데이터 확인하여 존재여부만 판단하기 때문에 불필요한 중복을 애초에 발생시키지 않음.
Minus 연산자 또한 Not Exists 서브쿼리로 변환하여 튜닝 가능.
#### 조인 방식 변경
Hash Join 사용할 때, NL/소트머지 조인 사용하도록 변경하면 소트 연산 생략 가능
### 인덱스를 이용한 소트 연산 생략
#### Sort Order By 생략
인덱스를 통해 소트연산이 생략된 경우, 부분범위 처리가 가능하게 되어 성능 개선 효과를 얻을 수 있음.
#### Top N 쿼리
- Top N 쿼리: 전체 결과집합 중 상위 N개 레코드만 선택하는 쿼리
- Top N Stopkey 알고리즘: COUNT(STOPKEY)
	조건절에 부합하는 레코드 중 ROWNUM으로 지정한 건수만큼 결과 레코드를 얻으면 거기서 바로 멈춤.
- 페이징 처리
	3 Tier 환경에서 대량의 결과집합을 조회할 때는 페이징 처리 기법 활용
```
select *
from (
      select rownum no, a.*
      from (
          /* SQL Body */
      ) a
      where rownum <= (:page * 10)
    )
where no >= (:page -1) *10 + 1
```
#### 최솟값/최댓값 구하기
인덱스를 이용하려면 조건절 컬럼과 MIN/MAX 함수 인자 컬럼이 모두 인덱스에 포함되어야 함.
- Sort(Aggregate) 오퍼레이션: 전체 데이터를 읽으면서 값 비교(정렬x)
- First Row Stopkey 알고리즘: 'First Row' 조건을 만족하는 레코드를 하나 찾았을 때 탐색 정지
(Top N Stopkey 알고리즘은 모든 컬럼이 인덱스에 포함되어 있지 않아도 작동)
#### 이력 조회
- 상태변경이력에서 인덱스가 조건절, 변경일자 등으로 지정되어서 MAX/MIN을 조회하는 경우, 'First Row Stopkey' 알고리즘 작동
- MAX/MIN이 아니라, 레코드를 조회해야하는 경우 'Top N Stopkey' 알고리즘 작동
- INDEX_DESC 힌트 활용
인덱스 역순으로 읽도록 하여 rowonum 조건절 사용하여 Top N처럼 사용
- KEEP절 활용
KEEP (DENSE_RANK LAST ORDER BY 변경일자, 변경순번)
변경일자와 변경순번 기준으로 마지막 순위에 해당하는 데이터를 대상으로 집계

| 구분 | First Row Stopkey | Top N Stopkey |
| --- | --- | --- |
| 사용 방법 | MIN, MAX | ORDER BY + ROWNUM |
| 조회 목적 | 최소값, 최대값 조회 | 상위 N개 레코드 조회 |
| 조회 컬럼 | 집계 대상 컬럼 | 여러 컬럼 조회 가능 |
| 주요 실행계획 | FIRST ROW | COUNT STOPKEY |
| 인덱스 스캔 | 최소값 또는 최대값 위치로 접근 | 순차 또는 역순 스캔 |
| 처리 중단 시점 | 최소값 또는 최대값을 찾으면 중단 | N건을 찾으면 중단 |
| 소트 연산 | 생략 가능 | 생략 가능 |
| 인덱스 미포함 컬럼 조회 | 제약 있음 | 테이블 액세스로 조회 가능 |
| 부분범위 처리 | 가능 | 가능 |
| 활용 예시 | 최종 변경일자 조회 | 최종 변경이력 레코드 조회 |
#### Sort Group By 생략
그룹핑 연산에도 인덱스 활용 가능
- Sort Group By Nosort 오퍼레이션
	 인덱스 순서대로 탐색하여 테이블 액세스하다가 인덱스 컬럼 값 변경 시, 그전 인덱스의 집계 값을 구해서 운반단위에 저장
### SortArea 적게 사용
소트연산이 필요한 경우, 메모리 내에서 처리를 완료할 수 있도록 Sort Area를 적게 사용할 방법을 고려해야 함.
#### Sort 데이터 줄이기
#### Top N 소트
인덱스로 소트연산 생략이 불가하여 'Top N Stopkey' 알고리즘이 작동하지 않는 경우, 'Top N 소트' 알고리즘 사용
윈도우 함수 중 rank 나 row_number 함수는 max 함수보다 소트 부하가 적음(Top N 소트 알고리즘 작동하기 때문)
- SORT ORDER BY STOPKEY: 소트 연산 횟수(비교)와 Sort Area 사용량을 최소화

# 자격검정 3장: 3-1~3-2
### 인덱스 힌트
- INDEX 힌트를 컬럼명으로 지정할 때, 반드시 선두 컬럼부터 순서대로 명시해야 함.

### SQL Server에서 인덱스 힌트
1) 테이블 힌트: WITH(...)->특정 테이블에 적용
- 인덱스 ID를 사용
	- WITH(INDEX(0)): 힙(클러스터형 인덱스를 Scan하면서 조건으로 필터릴링)
    - WITH(INDEX(1)): 클러스터형 인덱스
    - WITH(INDEX(2)): 비클러스터형 인덱스
    클러스터형 인덱스가 없는 상황에서 0하면 테이블 Full Scan하면서 조건절 필터링하고, 1하면 구문 오류 발생
- 인덱스 이름 사용
	- WITH(INDEX(고객_PK))
	- WITH(INDEX=고객_PK)
- SEEK: B*Tree 탐색과 유사
	- WITH(INDEX(고객_PK), FORCESEEK)
    - WITH(INDEX(고객_PK), FORCESCAN)
- SCAN: Index Full Scan과 유사
2) 쿼리 힌트: OPTION(...)->쿼리 전체 적용
- OPTION에서 인덱스를 지정하려면 테이블 명시 필요
	OPTION(TABLE HINT(고객, INDEX(고객_PK)))
3) 조인 힌트->테이블 간 조인

INDEX RANGE SCAN
- 오라클은 NULL 레코드는 인덱스에 저장하지 않아서 단일 컬럼 인덱스에 IS NULL 조건으로는 INDEX RANGE SCAN 불가
- 문자형-숫자형 비교 시 문자형->숫자형 암시적 형변환되면, 선두컬럼이 가공되었으므로 INDEX RANGE SCAN 불가
- LIKE가 문자형 대상 연산자이므로 이로 인해 암시적 형변환되어 선두컬럼 가공되므로 INDEX RANGE SCAN 불가
- OR 조건에서 각각 수직 탐색할 Index가 존재한다면, Index Range Scan 가능

INDEX FULL SCAN
- 인덱스 리프 블록 전체 스캔
- 인덳스 선두 컬럼이 조건절에 없을 때 사용
- INDEX_FS 힌트 없음

INDEX FAST FULL SCAN
- 인덱스 리프 블록은 물리적으로 여러 익스텐트에 흩어진 상태로 저장되어, 인덱스 리프 블록끼리의 논리적인 연결 순서를 따르지 않고 익스텐트 전체를 Multiblock I/O 방식으로 Full Scan
-> 순서 미보장

INDEX SKIP SCAN
- 선두 컬럼에 조건이 있더라도 중간 컬럼에 대한 조건이 없거나, 선두 컬럼이 범위 검색 조건일 때 활용 가능
- 선두 컬럼이 IN 조건이라면 IN-LIST ITERATOR 방식을 통해 여러 개의 = 조건으로 나누어 처리 가능하니 주의 필요

### B*Tree 인덱스 구조
- **브랜치 블록의 각 로우의 키 값은 하위 블록이 갖는 값의 범위를 의미**
- 리프 블록 각 로우의 키 값과 테이블 로우의 키 값은 서로 일치
- 리프 블록끼리는 이중연결리스트 구조

B*Tree Index
- Balanced Index: 루트 블록에서 모든 리프 블록까지의 깊이는 동일하게 유지
- Index Fragmentation (인덱스 단편화): 데이터의 반복적인 INSERT, DELETE, UPDATE 및 블록 분할 등으로 인덱스 공간 활용이나 저장 구조의 효율이 떨어지는 현상
	- Index Skew (인덱스 편중): 일부 리프 블록에 빈 공간이 편중되는 현상
    - Index Sparse (인덱스 희소): 인덱스 블록 전반에 걸쳐 빈 공간이 많이 생기는 현상
    
비트맵 Index
- 데이터의 존재 여부를 0과 1로 표현하는 인덱스
- 대용량 DW 환경에 적합

함수기반 Index (Function-Based Index)
- 컬럼에 함수나 연산을 적용한 결과를 저장하는 인덱스

리버스 키 인덱스 (Reverse Key Index)
- 인덱스 키의 바이트 순서를 뒤집어서 저장하는 인덱스
- 순차 증가 키, 블록 경합

### 클러스터 인덱스 구조
- 비클러스터형 인덱스: 인덱스와 실제 테이블 데이터가 별도로 존재(테이블 접근 필요)
- 클러스터형 인덱스: 인덱스의 리프 블록 자체가 실제 테이블 데이터인 구조(테이블 접근 불필요)
	- PK가 아닌 컬럼으로도 클러스터형 인덱스를 생성 가능
    - 클러스터형 인덱스는 테이블 당 한 개만 생성 가능
    - 클러스터형 인덱스를 생성하면 다른 비클러스터형 인덱스들은 자동 재구성

```
SELECT *
FROM 업체
WHERE 업체명 like '대한%';

SELECT *
FROM 사원
WHERE 월급여 >= 3000000;

SELECT *
FROM 주문
WHERE 주문량 >= 100;

SELECT *
FROM 주문
WHERE 일시 >= TO_DATE(:dt, 'YYYYMMDD')
AND 일시 < TO_DATE(:dt, 'YYYYMMDD') + 1;

SELECT *
FROM 주문
WHERE 할인율 < CEIL(:dcrt);
-- FLOOR: 내림, CEIL: 올림
```
```
SELECT 주문번호, 주문일시, 고객ID, 총주문금액, 처리상태
FROM 주문
WHERE 주문상태코드 in (0,1,2,4,5)
AND 주문일자 between :dt1 and :dt2;
```
```
UPDATE 월별 계쫘상태
SET 상태구분코드='07'
WHERE 상태구분코드 <> '01'
AND 기준년월 = :BASE_DT
AND (계좌번호, 계좌일련번호) IN (SELECT 계좌번호, 계좌일련번호
FROM 계좌원장
WHERE 개설일자 LIKE :STD_YM||'%');
```
```
SELECT /*+USE_CONCAT*/ 거래일자
,...
FROM 일별지수업종별거래 A
WHERE 거래일자 BETWEEN :startDd AND :endDd
AND (지수구분코드, 지수업종코드) IN (('1','001'),('2','003'))
GROUP BY 거래일자;
```
##3-2. 테이블 액세스 최소화
### 테이블 랜덤 액세스
인덱스를 스캔한 후 인덱스의 ROWID를 통해 테이블 데이터 접근
- 인덱스의 컬럼 추가 시 성능 개선
- IOT(Index Organized Table)는 인덱스 리프 블록에 테이블 데이터가 함께 저장되므로 성능 개선
- 인덱스를 재생성하여도 테이블 데이터의 위치는 그대로이므로 성능 개선x
- 테이블을 인덱스 순으로 정렬하여 재생성하면 클러스터링 팩터가 개선되어 성능 개선

### 배치 I/O
- 읽는 블록마다 건건이 I/O Call을 발생시키는 비효율을 줄이기 위해 고안.
- 인덱스를 이용해 테이블 액세스할 때, 버퍼캐시에서 블록을 찾지 못하면 디스크 블록에서 읽게되는데, 이때 디스크 I/O Call을 미뤘다가 일정량 쌓이면 한꺼번에 처리
- 인덱스를 이용하더라도 데이터 정렬 순서가 매번 다를 수 있음.
- 부분처리 가능
