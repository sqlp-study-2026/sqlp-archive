---
week: 8
chapters: [6]
nickname: chan0e
---

# 6장

<!-- 이 아래에 본문을 쓰세요. 위의 --- 사이는 고치지 마세요. -->


## 파티션을 활용한 DML 튜닝
TODO

## Lock과 트랜잭션 동시성 제어

DML Lock은 다중 트랜잭션이 동시에 액세스하는 사용자 데이터의 무결성을 보호해 준다.
테이블 Lock과 로우 Lock이 존재한다.

### Row Lock
두 개의 동시 트랜잭션이 같은 로우를 변경하는 것을 방지한다.
Update or Delete를 진행 중인 로우를 다른 트랜잭션이 update or delete 할 수 없다. (배타적 모드를 사용하기 때문)
Insert에 대한 로우 LOCK은 Unique 인덱스가 있을 때만 발생한다. 서로 다른 값을 입력하거나 Unique 인덱스가 아예 없으면
Row Lock 경합은 발생하지 않는다.

### Table Lock(== TM Lock)
DML Row Lock을 설정하기에 앞서 Table Lock을 설정하는데, 현재 트랜잭션이 갱신 중인 테이블 구조를
다른 트랜잭션이 변경하지 못하게 막기 위해서다. 

테이블 Lock을 설정한 트랜잭션이 해당 테이블에서 현재 어떤 작업을 수행 중인지를 알리는 일종의 푯말이다.
어떤 푯말을 사용했는지에 따라 후행 트랜잭션이 수행할 수 있는 작업의 범위가 결정된다.
진행할 수 없다면 기다릴지, 포기할지 말이다.

``` sql
TODO :  TM LOCK 표 표시 및 어떻게 이해를 하면 좋을지에 대해 확인 필요

```

### Blocking과 DeadLock

Blocking
- 선행 트랜잭션이 설정한 Lock 때문에 후행 트랜잭션이 작업을 진행하지 못하고 멈춰 있는 상태
- 이를 해소하는 방법은 커밋 또는 롤백

DeadLock
- 두 트랜잭션이 각각 특정 리소스에 Lock을 설정한 상태에서 맞은편 트랜잭션이 Lock을 설정한 리소스에 또 Lock을 설정하려고 진행하는 상황
- 어느 한 트랜잭션을 롤백 하면 블로킹 상태에 놓이게 되고, 이 부분은 커밋 또는 롤백으로 해결 필요


## 트랜잭션 동시성 제어
동시성 제어는 비관적/낙관적으로 나뉘어진다.

### 비관적 동시성 제어
데이터를 조회하는 시점에 Lock을 획득하여 다른 트랜잭션의 변경을 방지한다.

```sql
-- 조회하면서 해당 행에 Lock 획득
SELECT sal
  FROM emp
 WHERE empno = 100
   FOR UPDATE; 

/*
* FOR UPDATE만 사용하게 되면 Lock을 기다리는 시간 때문에 동시성이 떨어질 수 있다.
* 
* # for update Lock 설정
* - for update nowait : Lock을 바로 얻지 못하면 오류 반환 
* - for update wait 3 : 최대 3초 대기 후에도 Lock을 얻지 못하면 오류 반환
* - for update of table_name.column : 해당 테이블에만 로우 Lock을 검
*/

-- 업무 로직 수행 후 변경
UPDATE emp
   SET sal = 3000
 WHERE empno = 100;

COMMIT;  -- Lock 해제
```

### 낙관적 동시성 제어
조회 시에는 Lock을 획득하지 않고, 데이터를 변경할 때 기존 값이나 버전 정보를 비교하여 충돌 여부를 확인한다.

```sql
-- 최초 조회 결과: sal = 2500, version = 1
SELECT sal, version
  FROM emp
 WHERE empno = 100;

-- 최초 조회한 버전이 그대로일 때만 변경
UPDATE emp
   SET sal = 3000,
       version = version + 1
 WHERE empno = 100
   AND version = :old_version;
```

DML문 하나로만 다른 트랜잭션의 변경 여부를 확인할 수도 있다.

```sql
-- 버전 컬럼을 비교로 한 예시
UPDATE emp
   SET sal = 3000,
       version = version + 1
 WHERE empno = 100
   AND version = :old_version;

-- 데이터 값을 비교로 한 예시
UPDATE emp
   SET sal = 3000
 WHERE empno = 100
   AND sal = :old_sal;
```

## 채번 방식에 따른 INSERT 성능 비교
신규 데이터를 입력하려면 PK 중복을 방지하기 위한 채번이 선행되어야 하는데,
가장 많이 사용하는 채번 방식은 다음과 같다.

1. 채번 테이블
2. 시퀀스 오브젝트
3. MAX + 1 조회

TODO: 해당 섹션은 전체적인 개념에 있어서는 중요한 개념이겠지만 SQLP시험대비로는 조금 우선순위가 낮다고 판단하여
      추 후 정리하도록 하겠다.





