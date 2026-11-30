ALTER TABLE functions ADD COLUMN color TEXT CHECK (color IN ('green', 'yellow', 'orange'));
ALTER TABLE functions ADD COLUMN is_care BOOLEAN NOT NULL DEFAULT false;

CREATE TABLE ingredient_color_rules (
    ingredient_id BIGINT PRIMARY KEY REFERENCES ingredients (id) ON DELETE CASCADE,
    color_leave_on TEXT NOT NULL CHECK (color_leave_on IN ('green', 'yellow', 'orange')),
    color_rinse_off TEXT NOT NULL CHECK (color_rinse_off IN ('green', 'yellow', 'orange')),
    reason TEXT NOT NULL,
    source TEXT NOT NULL
);

ALTER TABLE ingredient_color_rules ENABLE ROW LEVEL SECURITY;
