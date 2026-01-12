import boto3
import os
import json
import urllib.parse

def lambda_handler(event, context):
    bucket_name = os.environ["BUCKET_NAME"]
    object_key = urllib.parse.unquote(event["queryStringParameters"]["filename"])

    s3 = boto3.client("s3")
    url = s3.generate_presigned_url(
        ClientMethod="get_object",
        Params={"Bucket": bucket_name, "Key": object_key},
        ExpiresIn=300  # 5 minutes
    )

    return {
        "statusCode": 200,
        "body": json.dumps({"download_url": url}),
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        }
    }
