# クラウド公開用（Render など）。Neon のデータベースにつなぐ。データは投入済み
FROM python:3.13-slim
RUN useradd -m -u 1000 user
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt fastapi-mail
COPY src/ .
COPY refdata /refdata
RUN ln -s /refdata /app/refdata && mkdir -p result graph \
 && cp /refdata/cox_ph_covariates_os.csv /refdata/cox_ph_covariates_pfs.csv result/ \
 && chown -R user /app
USER user
EXPOSE 8080
CMD ["sh", "-c", "uvicorn main:app --host=0.0.0.0 --port=${PORT:-8080}"]
