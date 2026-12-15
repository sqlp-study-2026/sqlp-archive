---
week: 7
chapters: [6]
nickname: chan0e
---

# 6장

<!-- 이 아래에 본문을 쓰세요. 위의 --- 사이는 고치지 마세요. -->

## 인덱스와 DML 성능
DML 시에 테이블 뿐만아니라 인덱스에도 그 데이터를 넣어줘야한다.
인덱스는 정렬된 자료구조이기 때문에 수직적 탐색을 통해 입력할 블록을 찾아야한다.

따라서, 삽입, 삭제, 변경 할 때 각 인덱스에 데이터를 넣어줘야하는데 변경할 때는 삭제와 삽입이 동시에 일어나게 된다.
이로인해 인덱스 개수가 DML 성능에 영향을 미치는 부분임을 고려해야 한다.

## 무결성 제약과 DML 성능
DB에 논리적으로 의미 있는 자료만 저장되게 하는 데이터 무결성 규칙이 존재한다.
1. 개체 무결성
2. 참조 무결성
3. 도메인 무결성
4. 사용자 정의 무결성 등

PK,FK 제약은 실제 데이터를 조회해 봐야 하기 때문에 성능에 더 큰 영향을 미친다.


## Redo와 Undo
오라클은 트랜잭션을 재현하는 데 필요한 정보를 로깅하는 것이 Redo,
트랜잭션을 롤백함으로써 현재를 과거 상태로 되돌리는 것이 Undo 이다.

오라클은 데이터를 입력, 수정, 삭제할 때마다 Undo 세그먼트에 기록을 남긴다.
Undo 데이터를 기록한 공간은 해당 트랜잭션이 커밋하는 순간 다른 트랜잭션이 재사용할 수 있는
상태로 바뀐다.

Redo의 목적
1.DB 복구
물리적으로 디스크 깨지는 등에 복구하기 위해 사용

2. Cache Recovery
버퍼캐시에 저장된 변경사항이 디스크로 저장되기 전에 인스턴스가 비정상적으로
종료될 때를 대비

3. Fast Commit
트랜잭션에 의한 변경사항을 Append 방식으로 로그 파일에 기록 먼저 후,
변경된 메모리 버퍼블록과 데이터파일 블록 간 동기화는 DBWR을 이용해 나중에 배치 방식으로 수행

Undo의 목적

1. Transaction Rollback
트랜잭션에 의한 변경사항을 최종 커밋하지않고 롤백할 때 사용

2. Transaction Recovery
시스템이 셧다운된 시점에 아직 커밋되지 않았던 트랜잭션들을 모두 롤백할 때 사용

3. Read Consistency
Consistency 모드로 데이터를 읽는 오라클에선 동시 트랜잭션이 많을수록
블록 I/O가 증가되고 그게 곧 성능 저하로 이어진다. 이때 Undo 사용

위 3번을 이해하기 위해서는 MVCC(Multi-Version Concurrency Control) 모델을 알아야함.

### MVCC(Multi-Version Concurrency Control)
Undo를 이용해 데이터의 과거 버전을 재구성함으로써 읽기 일관성을 보장하는 동시성 제어 방식이다.
이 부분을 이해하기 위해 아래 내용의 개념을 알아야한다.

### SCN(System Commit Number)
변경의 커밋 시점과 조회 시점을 판단하는 기준
- 블록 SCN : 각 블록이 마지막으로 변경된 시점을 관리하기 위해 모든 블록 헤더에 SCN이 있음
- 쿼리 SCN : 모든 쿼리는 글로벌 변수인 SCN 값을 먼저 확인하고서 읽기 작업을 시작하는데 이를 쿼리 SCN이라고 함

### Current Read
디스크에서 캐시로 적재된 원본 블록을 현재 상태 그래도 읽는 방식
DML의 실제 변경에 사용

### Consistent Read
Query SCN을 기준으로 일관된 버전의 블록을 읽는다.
즉, 쿼리가 시작된 이후에 다른 트랜잭션에 의해 변경된 블록을 만나면
원복 블록으로부터 복사본(CR Copy)블록을 만들고, 거기에 Undo 데이터를 적용함으로써
쿼리가 시작된 시점으로 되돌려서 읽는 방식을 말한다.

CR Block
Undo를 적용해 재구성한 일관된 블록 버전

> 여기서 중요한 부분은 Consistent Read의 읽기 방식이다.

Oracle의 Consistent Read는 SELECT의 Query SCN을 기준으로 읽기 일관성을 보장한다.
현재 블록에 조회 기준 시점 이후의 변경이 존재하면 즉, 블록 SCN이 쿼리 SCN보다 클경우 
현재 블록의 복사본을 생성하고 UNDO를 적용해 과거 시점의 CR Block을 재구성한다.
이를 통해 실제 데이터 블록은 변경하지 않고, SELECT에는 일관된 시점의 데이터를 제공한다.


## 트랜잭션 데이터 저장 과정
1. DML 문을 실행하면 Redo log buffer에 변경사항을 기록 
2. 버퍼블록에서 데이터를 변경한다. 버퍼캐시에서 블록을 못찾으면 데이터파일에서 읽는 작업부터 함.
3. 커밋
4. LGWR 프로세스가 Redo 로그버퍼 내용을 로그파일에 일괄저장 (Write Ahead Logging)
5. DBWR 프로세스가 변경된 버퍼블록들은 데이터파일에 일괄저장

4,5번의 동작은 주기적으로 깨어나 각각 더티블록과 redo로그버퍼를 파일에 기록한다.
즉, 커밋시점에는 적어도 Redo 로그버퍼 내용을 로그파일에 기록하며 이를 Log Force at Commit이라고 부른다.


## Commit과 DML, 성능
Commit은 트랜잭션에서 수행한 데이터 변경을 영구적으로 확정하는 명령어다.
DML은? 데이터 블록을 변경하는 작업이다.

데이터 블록 변경하는 작업을 끝내고 반영하기 위해서는 Commit이 필요한데, Commit이 완료되기전 까지의 단계를
적은것이 바로 위에 적은 **트랜잭션 데이터 저장 과정**이 있음을 생각하자.

<img width="900" height="600" alt="image" src="https://github.com/user-attachments/assets/10217f0d-0c19-4a37-b6be-c15ace21000c" />


## DB call
SQL은 아래 세 단계의 DB Call이 존재한다.

1.Parse Call
- SQL 파싱과 최적화를 수행하는 단계로 SQL과 실행계획을 라이브러리 캐시에서 찾으면 최적화 단계는 생략가능
  
2.Execute Call
- SQL을 실행하는 단계 (DML은 이단계에서 끝)
  
3.Fetch Call
- 데이터를 읽어 사용자에게 결과집합을 전송하는 과정으로 SELECT 문에서만 나타남.
- 전송할 데이터가 많을 때는 Fetch Call이 여러번 발생함

위치에 따라 User Call과 Recursive Call로 나눌 수 있다.

PL/SQL로 작성함 사용자 정의 함수/프로시저/트리거에 내장된 SQL을 실행할 때는 **Recursive Call** 이고,
**User Call**은 애플리케이션 등 DBMS 외부에서 네트워크를 통해 DBMS에 작업을 요청하는 호출이다.

DB Call 들이 많으면 성능에 영향을 준다.
그 중 User Call이 네트워크를 경유하기 때문에 네트워크 왕복 비용 + DBMS 내부 작업 처리 비용도 같이 들어가기 때문에
Array Processing과 Fetch Size 조정을 통해 네트워크 왕복 횟수를 줄일 수 있다.

## 인덱스 및 제약 해제를 통한 대량 DML 튜닝
인덱스와 무결성 제약 조건은 DML 성능에 큰 영향을 준다.
인덱스는 DML 수행 시 테이블 데이터와 함께 인덱스 테이블에도 같은 데이터, Redo, Undo 등 추가비용을 유발하고,
무결성 제약조건은 DML 수행 시 pk/uk 중복 여부, fk 참조 관계 및 데이터 유효성을 검사해야하므로 ㅜ가적인 처리 비용이 발생한다.

동시 트랜잭션 없이 대량 데이터를 적재하는 배치 프로그램에서는 이들 기능을 해제하여 성능 개선 효과를 얻을 수 있다.


## 수정가능 조인 뷰와 Merge문
여기서는 Merge문만 알아보기로 하자.

merge문은 Source 테이블 기준으로 Target 테이블과 Left Outer 방식으로 조인해서 조인에 성공하면
update, 실패하면 insert 한다. upsert(insert + update)라고도 한다.

```sql
MERGE INTO 타겟테이블 T
USING 소스테이블 S
   ON (T.KEY = S.KEY)

WHEN MATCHED THEN
    UPDATE SET
        T.COL1 = S.COL1,
        T.COL2 = S.COL2

WHEN NOT MATCHED THEN
    INSERT (KEY, COL1, COL2)
    VALUES (S.KEY, S.COL1, S.COL2);
```
merge문은 활용하면 SQL문은 한 번만 수행한다.

실행계획은 다음과 같이 나타난다.

```sql
MERGE STATEMENT
  MERGE 타겟테이블
    VIEW
      HASH JOIN OUTER
        TABLE ACCESS FULL 소스테이블
        TABLE ACCESS FULL 타겟테이블
```

## Direct Path I/O 활용
버퍼캐시를 경유하지 않고, 곧바로 데이터 블록을 읽고 쓸 수 있는 기능을 Direct Path I/O라고 한다.
그 기능이 작동하는 경우는 아래와 같다.

1. 병렬 쿼리로 Full Scan을 수행할 때
2. 병렬 DML을 수행할 때
3. Direct Path Insert를 수행할 때
4. Temp 세그먼트 블록들을 읽고 쓸 때
5. direct 옵션을 지정하고 export를 수행할 때
6. nocache 옵션을 지정한 LOB 컬럼을 읽을 때

이 중에서 1-3번이 중요하면서 활용도가 높다.

### Direct Path Insert
일반적인 Insert가 느린 이유는 다음과 같다.

*HWM : 테이블이 데이터를 저장하면서 어디까지 공간을 사용했는지 나타내는 기준점 
- DELETE로 데이터를 제거하더라도 HWM은 낮아지지 않으므로, 데이터가 적거나 없어도 불필요한 블록 스캔이 발생할 수 있음.
- TRUNCATE 또는 테이블 재구성 등의 작업으로 HWM을 낮출 수 있음
  
1. HWM 아래쪽에 있는 블록 중 데이터를 입력할 수 있는 블록을 Freelist에서 찾는다. (데이터 입력이 가능한 블록을 목록으로 관리하는 list)
2. Freelist에서 할당받은 블록을 버퍼캐시에서 찾음
3. 버퍼캐시에 없으면 데이터파일에서 읽어 버퍼캐시에 적재
4. insert 내용을 undo 세그먼트에 기록
5. insert 내용을 redo 로그에 기록

Direct Path Insert를 사용하면 빠른 이유는 다음과 같다.

1. Freelist를 참조하지 않고 HWM 바깥 영역에 데이터를 순차적으로 입력
2. 블록을 버퍼캐시에서 탐색하지 않음
3. 버퍼캐시에 적재하지 않고, 데이터 파일에 직접 기록
4. Undo 로깅을 안함
5. Redo 로깅을 안하게 할 수 있음 (alter table TABLE_A NOLOGGING; 로 모드 전환한 상태에서 Direct Path Insert 하면 된다.)














