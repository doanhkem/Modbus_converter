FROM python:3.13-alpine
ENV PYTHONUNBUFFERED=1
RUN mkdir /etc/Modbus_converter/
WORKDIR /etc/Modbus_converter/
RUN apk add build-base && \
  apk add git && \
  git clone https://github.com/doanhkem/Modbus_converter.git /etc/Modbus_converter/ && \
  pip install -r requirements.txt && \
  apk del build-base linux-headers pcre-dev openssl-dev && \
  rm -rf /var/cache/apk/*
CMD ["python", "main.py"]