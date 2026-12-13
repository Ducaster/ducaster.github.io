---
title: "제조 장비 매뉴얼 기반 멀티모달 RAG 챗봇"
layout: "manufacturing-rag"
date: '2026-05-01T00:00:00+09:00'
summary: "2026년 5월경 · 사내 NVIDIA DGX Spark에 모델 서빙 환경을 구축했다. 장비명과 오류 코드를 입력하면 매뉴얼에서 원인 설명과 관련 도면을 함께 찾는 챗봇을 개발했다."
description: "NVIDIA DGX Spark에서 vLLM 서비스를 용도별로 구성하고, 제조 장비 매뉴얼의 본문과 도면을 검색해 답변에 원문 페이지와 그림을 연결한 과정."
showCards: true
showDate: false
showAuthor: false
showPagination: false
showTableOfContents: false
showRelatedContent: false
showHeadingAnchors: false
role: "GPU 인프라 구축 · RAG 개발"
intro: "사내 NVIDIA DGX Spark에 vLLM 기반 모델 서빙 환경을 구축했다. 장비별 오류 코드로 매뉴얼을 검색하고 답변에 관련 도면과 원문 페이지를 표시하는 기능을 개발했다."
architecture:
  caption: "Dify에서 문서 등록과 검색을 시험했다. 작업자가 질문하면 FastAPI가 Dify 지식베이스와 자체 검색 API에서 답변 근거를 찾는다."
  alt: "DGX Spark의 문서 등록과 질의응답 구조. 문서와 페이지 정보는 PostgreSQL에, 본문과 도면의 벡터는 Qdrant의 별도 컬렉션에 저장한다. React에서 질문을 받으면 FastAPI가 검색 결과를 재정렬하고 모델에 답변을 요청한 뒤 인용 출처를 대조한다."
serving:
  - path: "문서 등록"
    stages:
      - name: "문서 인식"
        models:
          - [OCR, Qianfan-OCR]
      - name: "임베딩"
        models:
          - [본문, Qwen3-Embedding-0.6B]
          - [도면, Qwen3-VL-Embedding-2B]
  - path: "질의응답"
    stages:
      - name: "검색 결과 재정렬"
        models:
          - [본문, BGE-reranker-v2-m3]
          - [도면, Qwen3-VL-Reranker-2B]
      - name: "답변 생성"
        models:
          - [LLM, Qwen3.5-9B]
figures:
  - src: workflow.svg
    title: "Dify 시험 워크플로우"
    alt: "Dify에서 질문을 분류하고 지식베이스, 메타데이터, 이미지 검색 결과를 합친 뒤 답변을 생성하고 검증하는 시험 흐름."
    caption: "장비명과 오류 코드로 검색 조건을 정하고, 세 경로에서 찾은 자료 중 중복을 걸러 내는 과정을 Dify에서 시험했다."
  - src: pipeline.svg
    title: "매뉴얼 처리와 검색 구조"
    alt: "PDF에서 추출한 본문과 그림에 문서 정보와 페이지 번호를 연결한다. FastAPI는 선택한 근거의 텍스트와 출처 정보를 답변 모델에 보낸다."
    caption: "PostgreSQL에 문서 ID와 페이지 번호, 그림의 위치와 저장 경로를 기록했다. 본문과 도면을 따로 검색해도 원문의 어느 쪽에서 가져왔는지 알 수 있다."
examples:
  - model: A1
    page: 24
    section: "투입부"
    sensor: S1
    location: "투입구"
    fragment: "투입구의 S1 센서가 제품을 감지하지 못함"
    diagram: inlet
  - model: B2
    page: 58
    section: "배출부"
    sensor: S2
    location: "배출구"
    fragment: "배출구의 S2 센서가 제품을 감지하지 못함"
    diagram: outlet
stack: [NVIDIA DGX Spark, Docker Compose, vLLM, Ollama, Python, FastAPI, Dify, Qdrant, PostgreSQL, MinerU, Qianfan-OCR, React]
---

## 상세 수행 내용

- **서로 다른 장비에 같은 오류 코드가 있을 때**
  오류 코드만 검색하면 다른 장비의 설명이 섞일 수 있다. 장비명과 문서 유형으로 먼저 범위를 좁힌 뒤, 그 안에서 질문과 의미가 가까운 문단을 찾았다.

- **오류 코드와 원인 설명이 따로 검색될 때**
  매뉴얼을 글자 수에 맞춰 나누면 표의 한 행이 중간에서 끊길 수 있다. MinerU나 Qianfan-OCR로 추출한 본문을 표와 오류 코드 항목의 경계에 맞춰 나눠 코드와 설명이 한 번에 검색되도록 했다.

- **부품 위치가 도면에만 나올 때**
  본문 검색만으로는 그림 속 부품을 찾기 어렵다. Qdrant에 본문과 이미지 컬렉션을 따로 만들고, 문단과 도면을 각각 검색했다. 자료 유형에 맞는 모델로 검색 순위를 다시 매긴 뒤 답변에 쓸 근거를 골랐다.

- **답변의 그림과 출처를 대조할 때**
  FastAPI에서 선택한 근거로 인용 목록을 만들고, 답변 모델에는 본문과 페이지 번호, 그림 링크를 텍스트로 전달했다. 답변에 붙은 출처가 선택한 자료와 일치하는지, 선택한 그림의 링크가 빠지지 않았는지 검사했다.
