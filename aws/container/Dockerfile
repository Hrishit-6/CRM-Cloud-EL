# AWS Lambda Container Image for Scikit-learn ML Inference
FROM public.ecr.aws/lambda/python:3.12

COPY ml/requirements.txt ${LAMBDA_TASK_ROOT}/ml/requirements.txt
RUN pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/ml/requirements.txt boto3

COPY ml/ ${LAMBDA_TASK_ROOT}/ml/
COPY aws/lambdas/predict_handler.py ${LAMBDA_TASK_ROOT}/predict_handler.py

CMD ["predict_handler.lambda_handler"]
