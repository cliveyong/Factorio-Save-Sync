import json
import boto3
import os

s3 = boto3.client("s3")

bucket_name = os.environ["BUCKET_NAME"]

def lambda_handler(event, context):
    try:
        body = json.loads(event["body"])
        save_name = body["filename"]

        url = s3.generate_presigned_url(
            "put_object",
            Params={"Bucket": bucket_name, "Key": save_name},
            ExpiresIn=900  # 15 minutes
        )

        return {
            "statusCode": 200,
            "body": json.dumps({"upload_url": url}),
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type"
            }
        }

    except Exception as e:
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(e)})
        }
