FROM python:3.12-slim
WORKDIR /app
COPY calculator.py car_rating.py risk_assessment.py catalogs.py presentation.py community_bot.py web_demo.py ./
COPY examples/catalog.json examples/catalog.json
USER 65534:65534
ENTRYPOINT ["python", "-B", "community_bot.py"]
CMD ["--lang", "en", "--command", "/cars"]
