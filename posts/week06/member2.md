---
week: 6
chapters: [5]
nickname: chan0e
---

# 5장

<!-- 이 아래에 본문을 쓰세요. 위의 --- 사이는 고치지 마세요. -->

# 소트 연산에 대한 이해
SORT는 PGA에 할당한 Sort Area에서 이루어지는데 두 가지 유형으로 나뉘어 진다.

1. In-Memory Sort
   - 전체 데이터의 정렬 작업을 메모리 내에서 완료하는 것
2. To-Disk Sort
   - 할당받은 Sort Area 내에서 정렬을 완료하지 못해 디스크 공간까지 사용하는 경우

Sort Join에서도 학습을 하였지만, 데이터 양이 많을 때는 정렬된 중간집합을 Temp Tablespcae 공간에
임시 세그먼트를 만들어 저장한다. 이 중단 단계의 집합을 **'Sort Run'** 이라고 부른다.
이 후, 최종 결과 집합을 얻기 위해 Merge 하는 과정을 가지게 된다.

## 소트 오퍼레이션
소트 연산에서 처리할 데이터량이 많을 때 디스크 I/O 까지 발생시키고, 부분범위 처리를 불가하게 함으로써
OLTP 환경에서 애플리케이션 성능을 저하시키는 주요인이 되기도 한다. 따라서, SORT가 발생되지 않도록 하거나, 메모리 내에서 SORT를
완료할 수 있도록 해야한다.

실행계획에서 소트를 발생시키는 오퍼레이션에 어떤 것들이 있는지 확인해보자.

1) Sort Aggragte
실제로는 데이터를 정렬하지 않고, Sort Area만 사용한다는 의미로 전체 로우를 대상으로 집계를 수행할 때 나타난다.
쿼리에서는 예를들어, SUM, MAX, MIN, AVG 같은 집계 함수들이다.

2) Sort Order By
데이터를 정렬할 때 나타난다.

```sql
select * from A order by A.id;
```

3) Sort Group By
소팅 알고리즘을 사용해 그룹별 집계를 수행할 때 나타난다.
그룹으로 묶인 컬럼의 데이터가 많지 않다면 집계할 대상 레코드가 아무리 많아도 Temp Tablespace를 쓰지 않는다.
   
```sql
select A.id
from A
group by A.id
order by A.id;
```

실행계획에서 Hash Group by로 나오는 부분도 위 내용과 동일하며 다만, Order by 절을 명시하지않으면 Hash Group By
방식으로 처리한다. (오라클 10gR2 버전)

> Sort Group By는 소팅 알고리즘을 사용해 값을 집계한다는 의미이며, 결과의 정렬을 의미하지 않는다.
> 따라서, 논리적인 정렬 순서를 보장하기 위해 Order By를 명시 해야 한다.

4) Sort Unique
메인 쿼리와 조인하기 전에 중복 레코드를 제거하기 위해 Sort Unique 오퍼레이션이 나타난다.
Union, Minus, Intersect,Distinct 같은 집합 연산자를 사용할 때도 오퍼레이션이 나타난다.

PK/Unique 제약 또는, Unique 인덱스를 통해 유일성이 보장된다면 해당 오퍼레이션은 생략된다.

5) Sort Join
소트 머지 조인을 수행할 때 나타난다.














