# Real-World Blood Bank Workflow

## Workflow Diagram (Text)

Donor Registration -> Eligibility Validation (age 18-60, health check, 90-day donation gap) ->
Donation Request Created -> Admin/Doctor Approval ->
Lab Testing (Safe/Unsafe) ->
If Safe: Create Blood Stock Batch (collection + expiry) ->
Expiry Monitor marks outdated stock automatically ->
Patient/Hospital Request Created (Normal/Emergency) ->
Priority Engine checks Emergency first ->
Stock Allocation by Earliest Expiry (FIFO) ->
Request Approved + Units Issued ->
Delivery/Usage Recorded ->
Critical Event Logged to Blockchain.

## CSV Structures for Production Import/Export

### donors.csv
- donor_id
- full_name
- age
- blood_group
- contact_number
- address
- last_donation_date
- health_conditions
- is_active
- created_at

### donations.csv
- donation_id
- donor_id
- units
- requested_on
- approved_by
- status
- testing_status
- remarks

### stock_batches.csv
- stock_id
- blood_group
- units
- collection_date
- expiry_date
- testing_status
- is_expired
- source_donation_id

### blood_requests.csv
- request_id
- patient_name
- hospital_name
- blood_group
- units_required
- priority
- status
- request_date
- approved_at
- notes

### issues.csv
- issue_id
- request_id
- issued_units
- issued_on
- issued_to
- delivery_status

### blockchain_events.csv
- block_index
- timestamp
- event_type
- payload_json
- previous_hash
- current_hash
