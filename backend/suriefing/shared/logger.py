import logging

from suriefing.shared.config import settings


logging.basicConfig(
    level=settings.log_level,
    format='%(asctime)s.%(msecs)03d [%(levelname)-8s] %(name)-35s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
)
logging.getLogger().handlers[0].addFilter(logging.Filter(__name__.split('.')[0]))

def getLogger(name: str | None = None):
    if not name or not isinstance(name, str) or name == '__main__':  # python -m 으로 실행한 파일은 __main__ → 필터에 걸리지 않게 루트 이름 사용
        return logging.getLogger('suriefing')
    return logging.getLogger(name)
