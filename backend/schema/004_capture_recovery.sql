ALTER TABLE devices ADD COLUMN last_seen INTEGER;
DROP INDEX one_open_exam_per_device;
CREATE UNIQUE INDEX one_open_exam_per_device ON exams(device_id) WHERE status IN ('awaiting_upload','capturing','offline','capture_failed');
