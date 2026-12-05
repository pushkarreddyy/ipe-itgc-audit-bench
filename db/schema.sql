DROP TABLE IF EXISTS prod_deployments;
DROP TABLE IF EXISTS pr_approvals;
DROP TABLE IF EXISTS git_commits;
DROP TABLE IF EXISTS sso_auth_logs;
DROP TABLE IF EXISTS uar_campaigns;
DROP TABLE IF EXISTS iam_accounts;
DROP TABLE IF EXISTS hr_terminations;
DROP TABLE IF EXISTS backup_jobs;

CREATE TABLE hr_terminations (
    emp_id VARCHAR PRIMARY KEY,
    full_name VARCHAR NOT NULL,
    dept VARCHAR NOT NULL,
    local_tz_offset VARCHAR NOT NULL,
    term_ts_utc TIMESTAMP NOT NULL,
    status VARCHAR NOT NULL
);

CREATE TABLE iam_accounts (
    acct_id VARCHAR PRIMARY KEY,
    emp_id VARCHAR,
    account_type VARCHAR NOT NULL,
    role VARCHAR NOT NULL,
    is_privileged BOOLEAN NOT NULL,
    created_ts_utc TIMESTAMP NOT NULL,
    disabled_ts_utc TIMESTAMP
);

CREATE TABLE uar_campaigns (
    campaign_id VARCHAR NOT NULL,
    acct_id VARCHAR NOT NULL,
    reviewer_id VARCHAR NOT NULL,
    action VARCHAR NOT NULL,
    review_period VARCHAR NOT NULL,
    signoff_ts_utc TIMESTAMP NOT NULL,
    PRIMARY KEY (campaign_id, acct_id)
);

CREATE TABLE sso_auth_logs (
    auth_id VARCHAR PRIMARY KEY,
    acct_id VARCHAR NOT NULL,
    login_ts_utc TIMESTAMP NOT NULL,
    outcome VARCHAR NOT NULL,
    source_system VARCHAR NOT NULL
);

CREATE TABLE git_commits (
    commit_sha VARCHAR PRIMARY KEY,
    author_id VARCHAR NOT NULL,
    repo VARCHAR NOT NULL,
    commit_ts_utc TIMESTAMP NOT NULL
);

CREATE TABLE pr_approvals (
    pr_id VARCHAR PRIMARY KEY,
    commit_sha VARCHAR NOT NULL,
    approver_id VARCHAR,
    merged_by VARCHAR NOT NULL,
    merged_ts_utc TIMESTAMP NOT NULL
);

CREATE TABLE prod_deployments (
    deploy_id VARCHAR PRIMARY KEY,
    pr_id VARCHAR NOT NULL,
    env VARCHAR NOT NULL,
    deploy_ts_utc TIMESTAMP NOT NULL,
    post_deploy_diff_reviewed BOOLEAN NOT NULL
);

CREATE TABLE backup_jobs (
    job_id VARCHAR PRIMARY KEY,
    db_name VARCHAR NOT NULL,
    job_status VARCHAR NOT NULL,
    restore_verified BOOLEAN NOT NULL,
    restore_ts_utc TIMESTAMP,
    run_ts_utc TIMESTAMP NOT NULL
);
