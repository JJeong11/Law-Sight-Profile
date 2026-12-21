# 로깅 설정 파일
# 프로젝트 전반에서 동일한 형식으로 로그를 남기기 위해 사용한다.

import logging


def get_logger(name: str) -> logging.Logger:
    """이름 기준 로거 반환"""
    logger = logging.getLogger(name)

    # 이미 핸들러가 붙어 있으면 중복 추가 방지
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)

    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s - %(name)s - %(message)s"
    )

    handler = logging.StreamHandler()
    handler.setFormatter(formatter)

    logger.addHandler(handler)
    return logger
