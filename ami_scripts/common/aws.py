"""AWS helpers shared by copy_to_s3 and ami_single_collection_processor."""
from __future__ import annotations

SERVICE_COPY_BUCKET = 'ami-carnegie-servicecopies'


def sso_session(profile_name: str | None):
    """A boto3 Session for an SSO profile, verified with STS get_caller_identity().

    Raises boto3/botocore errors (no credentials, expired SSO token, unknown profile) for the
    caller to handle in its own way.
    """
    import boto3
    session = boto3.Session(profile_name=profile_name)
    sts = session.client('sts')
    sts.get_caller_identity()
    return session
