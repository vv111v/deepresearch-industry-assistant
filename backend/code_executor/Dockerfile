FROM python:3.11.7-slim

WORKDIR /executor

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple \
    && pip config set global.trusted-host pypi.tuna.tsinghua.edu.cn

COPY code_executor/requirements.txt /executor/requirements.txt
RUN pip install --no-cache-dir -r /executor/requirements.txt

COPY code_executor/app.py /executor/app.py

EXPOSE 8001

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8001"]
