INSERT INTO product_categories (name, is_leave_on) VALUES
    ('Krem do twarzy', true),
    ('Serum', true),
    ('Tonik / Esencja', true),
    ('Żel do mycia', false),
    ('SPF', true),
    ('Inne', true)
ON CONFLICT (name) DO NOTHING;
