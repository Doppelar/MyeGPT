FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt fastapi-mail
COPY src/ .
COPY refdata /refdata
# ツールは作業フォルダからの相対パス refdata/ を使うため、同じ場所から見えるようにする
RUN ln -s /refdata /app/refdata && mkdir -p result graph \
 && cp /refdata/cox_ph_covariates_os.csv /refdata/cox_ph_covariates_pfs.csv result/
COPY local/seed.py .
EXPOSE 8080
CMD ["sh", "-c", "python seed.py && uvicorn main:app --host=0.0.0.0 --port=8080"]
