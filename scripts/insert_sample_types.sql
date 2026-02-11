-- Insert sample scenario types if not exists
INSERT INTO scenariotypes
    (type_name)
VALUES
    ('Grab Support'),
    ('Interviewer'),
    ('Staff - Boss'),
    ('Colleague'),
    ('Academic')
ON CONFLICT DO NOTHING;

-- Update existing scenarios to have type_id (example)
-- Adjust these IDs based on your actual data
UPDATE scenarios SET type_id = (SELECT id
FROM scenariotypes
WHERE type_name = 'Grab Support' LIMIT 1
) WHERE id IN
(1,2,3);
UPDATE scenarios SET type_id = (SELECT id
FROM scenariotypes
WHERE type_name = 'Interviewer' LIMIT 1
) WHERE id IN
(4,5,6);
UPDATE scenarios SET type_id = (SELECT id
FROM scenariotypes
WHERE type_name = 'Staff - Boss' LIMIT 1
) WHERE id IN
(7,8,9);
UPDATE scenarios SET type_id = (SELECT id
FROM scenariotypes
WHERE type_name = 'Colleague' LIMIT 1
) WHERE id IN
(10,11,12);
UPDATE scenarios SET type_id = (SELECT id
FROM scenariotypes
WHERE type_name = 'Academic' LIMIT 1
) WHERE id IN
(13,14,15);

-- Check results
SELECT
    st.type_name,
    COUNT(s.id) as scenario_count
FROM scenariotypes st
    LEFT JOIN scenarios s ON s.type_id = st.id
GROUP BY st.id, st.type_name
ORDER BY st.id;
