-- ============================================================
-- 4. Indexes (DRAFT — proposed for the final project)
-- MySQL already indexes every PRIMARY KEY, UNIQUE and FOREIGN KEY
-- column. These indexes support specific workloads beyond that.
-- ============================================================

-- Supports date-range searches on the room schedule (Query 1):
-- "which rooms are booked between two dates?"
CREATE INDEX idx_booking_starttime ON BOOKING (StartTime);

-- Supports the booking conflict check in the transaction demo:
-- "does this room already have a booking that overlaps this time?"
-- RoomID first (equality), then StartTime (range).
CREATE INDEX idx_booking_room_time ON BOOKING (RoomID, StartTime, EndTime);

-- Supports the overdue-shot search (Query 2):
-- "which shots are past their due date and not complete?"
CREATE INDEX idx_shot_due_status ON SHOT (DueDate, ShotStatus);
