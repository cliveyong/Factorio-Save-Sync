# Factorio Save Sync: AWS Cloud Sync Game Launcher

A lightweight Python launcher that syncs Factorio save files between devices (or friends) using AWS S3 and presigned URLs via a secure REST API.

## Key Technical Highlights
- **Presigned URL System for Secure File Syncing**
   - Built an automated save upload + download system that uses ephemeral signed S3 URLs on serverless architecture and cloud file access.
   - Python launcher requests URLs from an AWS API Gateway endpoint, the API triggers a lambda function that validates the filename, which returns a signed URL. 
- **Least-Privilege IAM Policy Design**
   - Replaced full-access policies with custom least-privilege IAM roles to prevent potential Lambda function vulnerabilities.
   - Implemented input validation and file type restrictions to enhance security controls and reduce risk from black hats.
- **Cross-Platform Save Directory Resolution**
   - Implemented ability to detect the device operating system and dynamically resolve the default save folder location on Windows/macOS/Linux.
- **Process-Aware Launcher with Auto-Sync**
   - Implemented process level monitoring to detect application close and automatically trigger save uploads after user is done playing.

## Tech Stack
- **Language:** Python 3.11
- **Cloud & Infrastructure:** AWS, Amazon S3, AWS Lambda, AWS API Gateway (REST API), AWS IAM
- **Security:** Presigned URL, Scoped IAM policies

## Prerequisites and How to Use:
1. Factorio installed on your system
2. Install dependencies
3. Declare the world to be saved in the .env file (ex. 'yourWorld.zip') along with API base
4. Run the launcher
   - First-time setup: The launcher will attempt to auto-detect your Factorio installation. If not found, you will be asked to locate it manually.