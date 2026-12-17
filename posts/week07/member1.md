---
week: 7
chapters: [6]
nickname: seonggg
---

# 6장

친절한SQL튜닝 6.1-6.2

## 1. 기본 DML 튜닝

### 1) DML 성능에 영향을 미치는 요소
#### 인덱스
인덱스는 정렬된 자료구조이므로 INSERT할 때, 수직적 탐색을 통해 입력할 블록을 탐색
테이블 레코드 하나를 DELETE할 때도, 인덱스 레코드 모두를 찾아서 삭제
UPDATE의 경우엔 인덱스 구성 컬럼의 값이 변경될 때, 인덱스에 기존을 삭제 후 삽입하여 두 개 오퍼레이션 발생
#### 무결성 제약
개체 무결성/ 참조 무결성/ 도메인 무결성/ 사용자 정의 무결성
- Check, Not NULL 제약
	정의한 제약조건을 준수하는지 확인
- PK/FK 제약
	실제 데이터를 조회하여 확인
#### 조건절
SELECT문과 실행계획이 다르지 않아 기본 인덱스 튜닝 원리 적용 가능
#### 서브쿼리
SELECT문과 실행계획이 다르지 않아 기본 인덱스 튜닝 원리 적용 가능
#### Redo 로깅
- Redo 로그
	데이터파일과 컨트롤 파일에 가해지는 모든 변경사항 기록
- 사용 목적
	- Database Recovery
    	물리적으로 디스크가 깨지는 등의 Media Fail 발생 시 데이터베이스 복구를 위해 백업해둔 Redo 로그 이용
    - Cache Recovery(Instance Recovery)
    	휘발성인 버퍼캐시에 저장된 변경사항이 아직 데이터 블록에 저장되기 전에 인스턴스가 비상적으로 종료되어 유실된 트랜잭션 데이터를 복구하기 위함
        - Roll Forward (Redo): 커밋·미커밋 변경사항 모두 재현
   	- Fast Commit
    	트랜잭션에 의한 변경 사항을 우선 Append 방식으로 빠르게 로그 파일에 기록하여, 변경된 메모리 버퍼블록과 데이터파일 블록 간 동기화는 나중에 배치 방식으로 일괄 수행
        갱신내용이 디스크에 기록되지 않고 버퍼블록에만 기록된 채 Redo 로그만 믿고 빠르게 커밋
- DML을 수행할 때마다 Redo 로그를 생성해야하므로 DML 성능에 영향 미침.
#### Undo 로깅
Redo는 트랜잭션을 재현하여 과거를 현재 상태로 되돌리고,
Undo는 트랜잭션을 롤백하여 현재를 과거 상태로 되돌림.
- 사용 목적
	- Transaction Rollback
    	변경사항을 최종 커밋하지 않고 롤백
    - Transaction Recovery
    	Instance Crash 발생 후 Redo를 이용해 roll forward 단계가 완료되면 최종 커밋되지 않은 변경사항까지 모두 복구
        Roll Back (Undo): 시스템이 셧다운된 시점에서 아직 커밋되지 않은 트랜잭션들을 모두 롤백
    - Read Consistency
    	읽기 일관성을 위함.
- **MVCC(Multi-Version Concurrency Control) 모델**
	데이터를 읽는 모드: Current/Consistent
    - Current 모드: 디스크에서 캐시로 적재된 원본(Current) 블록을 현재 상태 그대로 읽음.
    - Consistent 모드: 쿼리가 시작된 이후에 다른 트랜잭션에 의해 변경된 블록을 만나면 원본 블록으로부터 복사본 블록을 만들어 Undo 데이터를 적용함으로써 쿼리가 '시작된 시점'으로 되돌려 읽음.
    	즉, 데이터를 읽다가 블록 SCN이 쿼리 SCN보다 더 큰 블록을 만나면 복사본 블록을 만들어 Undo 데이터를 적용하여 쿼리 시작 시점으로 읽음.
	- SCN(System Change Number): 시스템에서 마지막 커밋이 발생한 시점 정보를 관리하는 Global 변수값
    	커밋 할 때마다 +1
    	- 블록 SCN: 각 블록이 마짐작으로 변경된 시점을 관리
        - 쿼리 SCN: 쿼리가 읽기 작업을 하기 전 SCN 먼저 확인
	SELECT문은 거의 항상 Conlsistent 모드로 읽음.
    DML문은 Consistent 모드로 대상 레코드를 찾아, Current 모드로 추가/변경/삭제
#### Lock
Lock을 너무 자주, 길게 사용하거나 레벨이 높을수록 DML 성능 느려짐.
하지만, Lock을 너무 적게, 짧게 사용하거나 레벨을 낮추면 데이터 품질이 저하됨.
그래서 세심한 동시성 제어 필요
- 동시성 제어
	동시에 실행되는 트랜잭션 수를 최대화(고성능)하면서도 입력/수정/삭제/검색 시 데이터 무결성을 유지(고품질)하기 위한 노력
#### 커밋
**i. DB 버퍼캐시**
	서버 프로세스는 버퍼캐시를 통해 데이터를 읽고 씀.
    버퍼캐시에서 변경된 블록(Dirty 블록)을 모아 주기적으로 데이터파일에 일괄 기록하는 작업은 DBWR(Database Writer) 프로세스가 처리
    
**ii. Redo 로그버퍼**
버퍼캐시는 휘발성이므로 DBWR 프로세스가 Dirty 블록들을 데이터파일에 반영할 때까지는 불안정.
하지만, 버퍼캐시를 유실하더라도 변경사항을 기록해둔 Redo 로그를 이용해 복구 가능.
그러나, Redo 로그도 파일이므로 디스크 I/O여서 느림.
해당 성능 문제를 해결하기 위해 Redo 로그 파일에 기록하기 전 먼저 로그 버퍼에 기록하고, 나중에 LGWR(Log Writer) 프로세스가 Redo 로그 파일에 배치 기록

**iii. 트랜잭션 데이터 저장 과정**
한 트랜잭션이 데이터를 변경->커밋->변경된 블록을 데이터파일에 기록
- Write Ahead Logging
: DML문 실행하여 Dirty 블록 기록 전 관련 Redo를 먼저 로그버퍼(디스크)에 기록
-> 버퍼블록에서 데이터를 변경(버퍼캐시에 블록 없으면, 데이터파일에서 부터 조회)
-> 커밋
-> LGWR 프로세스가 Redo 로그버퍼 내용을 로그파일에 일괄 저장
-> DBWR 프로세스가 변경된 버퍼블록들은 데이터파일에 일괄 저장
(DBWR는 커밋되지 않은 Dirty 블록도 기록 가능)
- Log Force at Commit
적어도 커밋 시점에는 Redo 로그버퍼 내용을 로그파일에 기록

**iv. 커밋=저장버튼**
서버 프로세스가 수행한 작업을 디스크에 기록하는 것이 커밋.
저장을 완료할 때까지 서버 프로세스는 다음 작업을 진행할 수 없음.
- Sync 방식
	Redo 로그버퍼에 기록된 내용을 LGWR 프로세스가 Redo로그(디스크)에 기록하는 작업이 완료해야 다음 작업 진행 가능
- 커밋을 자주 발행하면 트랜잭션 원자성(Atomicity)에 문제 발생
	매우 오래 걸리는 트랜잭션을 한번도 커밋하지 않고 진행하면 Undo 공간 부족으로 인해 시스템에 여러 부작용 발생 가능
### 2) 데이터베이스 Call과 성능
#### SQL 실행 Call
- Parse Call
	SQL 파싱과 최적화 수행
    SQL과 실행계획을 라이브러리 캐시에서 찾으면, 최적화 단계는 생략 가능
- Execute Call
	SQL 실행
- Fetch Call
	데이터를 읽어서 사용자에게 결과집합을 전송
    SELECT문만 수행, DML은 안함
#### Call
- User Call
	네트워크를 경유해 DBMS 외부로부터 인입되는 Call
    3-Tier 아키텍처에서 User Call은 WAS 서버에서 발생하는 Call
- Recursive Call
	DBMS 내부에서 발생하는 Call
    SQL 파싱과 최적화 과정에서 발생하는 SQL 실행 시 발생하는 Call
#### One SQL
성능을 위해 가급적 One SQL로 구현
- Insert Into Select
- 수정가능 조인 뷰
- Merge 문
### 3) Array Processing 활용
One SQL로 구현하지 않아도 Call 부하 줄이기 위해 일정 데이터를 몰아서 INSERT하도록 구현하여 Call을 줄이기
### 4) 인덱스 및 제약 해제를 통한 대량 DML 튜닝
대량의 데이터를 입력할 때 건건이 인덱스를 갱신하고 무결성 제약을 검증하는 것보다, 인덱스 및 제약조건을 비활성화한 후 데이터를 입력하고 다시 활성화하는 것이 성능에 유리함.
- DISABLE : '제약조건'을 비활성화하여 무결성 검증 부하 제거
- UNUSABLE : '인덱스'를 사용 불가능한 상태로 변경하여 인덱스 갱신 부하 제거
인덱스가 Unusable인 상태에서 데이터를 입력하려면 skip_unusable_indexes 를 true로 설정해야 함
단, SKIP_UNUSABLE_INDEXES는 UNUSABLE 상태의 Unique 인덱스 오류를 회피할 수 없음
```
alter session set skip_unusable_indexes = true;
```
#### Unique 인덱스를 사용하는 PK 제약
PK제약을 비활성화(DISABLE)하면서 인덱스를 Drop한 후, 데이터를 INSERT하고나서 다시 제약을 활성화(ENABLE)하여 자동으로 인덱스 생성 시 성능 굿
```
ALTER TABLE T DISABLE CONSTRAINT T_PK DROP INDEX;
-- 대량 데이터 INSERT
ALTER TABLE T ENABLE CONSTRAINT T_PK;
```
#### Non-Unique 인덱스를 사용하는 PK 제약
PK 제약을 비활성화하면서 인덱스를 유지하고, 인덱스를 UNUSABLE 상태로 변경하여 대량의 데이터를 입력함(인덱스 Drop 안해도 됨)
데이터 입력이 완료되면 인덱스를 REBUILD하고 제약조건을 다시 활성화함.

```
ALTER TABLE T DISABLE 
CONSTRAINT T_PK KEEP INDEX;
ALTER INDEX T_PK_IDX UNUSABLE;
-- 대량 데이터 INSERT
ALTER INDEX T_PK_IDX REBUILD;
ALTER TABLE T ENABLE CONSTRAINT T_PK;
```
#### NOVALIDATE 옵션
제약조건을 활성화할 때 기존에 입력된 데이터에 대한 무결성 검증을 생략하는 옵션.
단, NOVALIDATE 옵션을 사용하더라도 Unique 인덱스 생성 과정에서 필요한 중복 검사는 생략할 수 없음.

### 5) 수정가능 조인 뷰
- 조인 뷰: FROM 절에 두 개 이상 테이블을 가진 뷰
- 수정가능 조인 뷰: 입력, 수정, 삭제가 허용되는 조인 뷰
UPDATE절에 인라인 뷰를 넣고, 조인 결과를 이용해 원본 테이블을 수정하는 방식
```
-- 전통적 UPDATE: SELECT 2번하는 비효율 발생
UPDATE EMP E
SET E.SAL = (
    SELECT E.SAL * D.RATE
    FROM DEPT D
    WHERE D.DEPTNO = E.DEPTNO
)
WHERE EXISTS (
    SELECT 1
    FROM DEPT D
    WHERE D.DEPTNO = E.DEPTNO
);

-- 수정가능 조인 뷰
UPDATE (
    SELECT E.SAL, D.RATE
    FROM EMP E, DEPT D
    WHERE E.DEPTNO = D.DEPTNO
)
SET SAL = SAL * RATE;
```
#### 키 보존 테이블
- 조인 결과 집합에서도 원본 테이블의 각 행을 중복 없이 유일하게 식별할 수 있는 테이블
- 조인 뷰에 ROWID를 제공할 수 있는 테이블
- 조인 관계가 M:1인 경우, M쪽은 키 보존 테이블이고 1쪽은 비키 보존 테이블
  - 예시) EMP : DEPT = M : 1
  - EMP : 키 보존 테이블
  - DEPT : 비 키 보존 테이블
- 일반적으로 수정가능 조인 뷰에서는 키 보존 테이블의 데이터만 수정 가능
- 비 키 보존 테이블도 상대방 테이블의 조인 컬럼에 PK, UNIQUE 제약조건을 설정하거나 Unique 인덱스를 생성하여 키 보존이 보장되면 수정 가능
### 6) MERGE문 활용
MERGE문을 사용하면 PK나 UNIQUE 인덱스에 의한 키 보존 제약 없이도 UPDATE를 수행 가능
- UPDATE를 먼저 수행한 후 변경된 값을 기준으로 DELETE 조건을 판단
```
merge into customer t
using customer_delta s
on (t.cust_id = s.cust_id)
when matched then 
	update set ...
    	where ...
	delete where t.withdraw_dt is not null
when not matched then
	insert ...
    where ...
```
## 2. Direct Path I/O 활용
일반적으로, 읽으려는 블록을 먼저 버퍼캐시에서 찾고, 없는 경우 디스크에서 읽음. 데이터 변경할 때도 동일.
그러나 대량 데이터를 읽고 쓸 때 건건이 버퍼캐시를 탐색한다면 개별 프로그램 성능에는 오히려 좋지 않음.
### Direct Path I/O
오라클이 제공하는 버퍼캐시를 경유하지 않고 곧바로 데이터 블록을 읽고 쓸 수 있는 기능
**Direct Path I/O 작동 케이스**
- 병렬 쿼리로 Full Scan 수행
- 병렬 DML 수행(Direct Path Read, Direct Path Insert)
- Direct Path Insert 수행
- Temp 세그먼트 블록들을 읽고 쓸 때
- direct 옵션을 지정하고 export 수행
- nocache 옵션을 지정한 LOB 컬럼 읽을 때
#### 병렬 쿼리
parallel 또는 parallel_index 힌트 사용하면, 지정한 병렬도(Parallel Degree)만큼 병렬 프로세스가 동시에 작업 진행
```
select /*+ full(t) parallel(t 4) */ * from big_table t;
select /*+ index_ffs(t big_table_x1) parallel_index(t big_table_x1 4) */ count(*) from big_table t;
```
### Direct Path Insert
- 일반적 INSERT
	- Freelist에서 데이터를 입력할 수 있는 블록 탐색
    - Freelist에서 할당받은 블록을 버퍼캐시에서 탐색
    - 버퍼 캐시에 없으면, 데이터파일에서 읽어 버퍼캐시에 적재
    - INSERT 내용을 Undo 세그먼트에 기록
    - ISNERT 내용을 Redo 로그에 기록
- Direct Path Insert 방식
	- INSERT ... SELECT 문에 append 힌트 사용
    - parallel 힌트를 이용해 병렬모드로 INSERT
    - direct 옵션을 지정하고 SQL*Loader(sqlldr)로 데이터 적재
    - CTAS(create table ... as select) 문 수행
#### Direct Path Insert 방식이 빠른 이유
- Freelist를 참조하지 않고 HWM 바깥 영역에 데이터를 순차적으로 입력
- 블록을 버퍼캐시에서 탐색하지 않음
- 버퍼캐시에 적재하지 않고, 데이터파일에 직접 기록
- Undo 로깅 안함
- Redo 로깅 안하게 설정 가능 (nologging 모드 전환)
```
alter table t NOLOGGING;
```
#### Direct Path Insert를 이용한 Array Processing
append_values 힌트 사용
```
procedure insert_target(p_source in typ_source) is
begin
	forall i in p_source.firrst..p_source.last
    	insert /*+ append_values */ into target values p_source(i);
end insert_target;
```
#### Direct Path Insert 주의점
- Exclusive 모드 TM Lock이 걸려서, 커밋하기 전까지 다른 트랜잭션은 해당 테이블에 DML을 수행하지 못함.
- Freelist를 조회하지 않고 HWM 바깥 영역에 입력하므로 테이블 여유 공간 재활용하지 않음. 따라서, 비파티션 테이블이면 주기적으로 Reorg 작업 수행 필요.
### 3) 병렬 DML
병렬 DML 활성화하고서 parallel 힌트 사용하면 병렬 진행 가능
12c부터는 enable_paralle_dml 힌트도 지원
```
alter session enable parallel dml;

insert /*+ parallel(c 4) */ into 고객 c
select /*+ full(o) parallel(o 4) */ * from 외부가입고객 o;

update /*+ enable_parallel_dml full(c) parallel(c 4) */ 고객 c
set 고객상태코드='WD'
where 최종거래일시 < '20100101';
```
- 병렬 INSERT는 append 힌트 지정하지 않아도 Direct Path Insert 방식 사용
- 그래도 혹시 병렬 DML 작동하지 않을 수 있으니 append 힌트 같이 사용하는걸 권장
- 병렬 DML 사용 시, 테이블에 Exclusive 모드 TM Lock이 걸림
- INSERT/UPDATE/DELETE가 'PX COORDINATOR' 아래쪽에 나타나면 병렬 프로세스 작동


# SQL자격검정 3-3
### 인덱스 스캔 효율 판단
**- 인덱스 스캔 비효율**
	인덱스에서 읽은 블록 수(cr)에 비해 추출한 레코드 수(rows)가 적은 경우
**- 테이블 액세스 비효율**
  인덱스에서 추출한 레코드 수에 비해 최종 반환하는 레코드 수가 적은 경우
    
### OR Expansion
WHERE절의 OR 조건을 여러 개의 쿼리로 분리하여 UNION ALL 형태로 처리하는 쿼리 변환 기법
- USE_CONCAT: OR Expansion 유도
	소량 데이터 조회 및 개별 인덱스 활용에 유리
- NO_EXPAND: OR Expansion을 방지
	조회 대상이 많아 한 번의 Full Scan이 더 효율적일 때 유리
   
### LIKE 조건 처리
- NULL 허용 컬럼에 LIKE 사용 시, NULL인 데이터가 제외되므로 결과집합에 오류 발생 가능
- 숫자형 컬럼에 LIKE 사용 시, 암묵적 형변환 발생
```
-- 원래
WHERE 고객ID LIKE :CUST_ID || '%'
-- 암묵적 형변환
WHERE TO_CHAR(고객ID) LIKE :CUST_ID || '%'
```
- 추가적으로, Index Range Scan이 가능하다고 해서 효율적이라고 판단하면 안됨.

### 최적의 쿼리 및 인덱스 작성
```
주문상품_x1 : 주문일자 + 상품코드 + 주문수량 + 주문금액
select /*+ use_concat +*/ 상품코드, sum(주문수량), sum(주문금액)
from 주문상품
where 주문일자=to_char(sysdate, 'yyyymmmdd')
and (상품코드 like 'A16%
	or 상품코드 like 'K03%
    or 상품코드 like ' Z386%)
group by 상품코드
;
```
