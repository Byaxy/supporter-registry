# Operations Runbook

## Agent onboarding

1. Registry Admin opens Desk and creates the user with `admin.create_agent`.
2. Use the phone number as the login identifier; email is optional.
3. Record the temporary password securely and require first-login change.
4. Create an `Area Assignment` for each assigned village or parish.
5. Verify the user can see only the assigned area.
6. Agent signs in, changes password, and captures a test record only in a test site.

## Password reset

1. Registry Admin opens the user record in Desk.
2. Use `admin.reset_password`.
3. Deliver the temporary password by an approved channel.
4. Confirm the user changes it at first login.

## Duplicate merge

1. Coordinator opens `/review`.
2. Review the possible duplicate or duplicate tab.
3. Confirm the master record.
4. Use the merge dialog; interactions move to the master.
5. The source remains `Duplicate` for audit.

## Consent withdrawal

1. Field Agent opens their own supporter record, or a coordinator opens the review queue.
2. Choose `Withdraw consent`.
3. Select the method and enter the reason.
4. Confirm. The record becomes `Withdrawn` and is hidden from normal views.
5. Field Agents return to the supporter list automatically.

## Manual anonymisation

1. Confirm the erasure request is verified.
2. Ensure the supporter is already `Withdrawn`.
3. Registry Admin opens the record and chooses `Anonymise`.
4. Enter the verification note and confirm.
5. Identity, contact, notes, GPS, device, and interaction notes are cleared.
6. Area, sex, age bracket, and support level remain for aggregate history.
7. The action is recorded by `track_changes`, `anonymized_at`, and an audit comment.

## Export

1. Registry Admin or Campaign Manager opens `/exports`.
2. Choose Excel or PDF.
3. Select area, status, and optional search.
4. Enter a purpose.
5. Submit and download the private file.
6. Every export appears in the History tab with user, row count, purpose, and timestamp.

## Data breach or privacy incident

1. Do not delete evidence.
2. Disable affected accounts.
3. Preserve Error Log, Activity Log, Export Log, and access records.
4. Notify the data controller and DPO under the approved incident procedure.
5. Rotate credentials if credentials may be exposed.
6. Record the incident, scope, containment, and corrective actions.
