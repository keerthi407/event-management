-- Add more events with Andhra/Telugu themes
INSERT INTO events (title, description, category, date, time, location, organizer, capacity, registered_count, points_awarded) VALUES
('Sankranthi Cultural Celebrations', 'Celebrate Sankranthi with rangoli, traditional dance, and festive food', 'Cultural', DATE_ADD(CURDATE(), INTERVAL 5 DAY), '10:00:00', 'Open Air Theatre', 'Cultural Committee', 300, 0, 35),
('Telugu Literature Fest', 'Poetry recitation, story writing, and debates in Telugu', 'Cultural', DATE_ADD(CURDATE(), INTERVAL 12 DAY), '09:30:00', 'Seminar Hall', 'Telugu Sahitya Vedika', 100, 0, 25),
('Andhra Food Festival', 'Taste authentic Andhra cuisines - from Gongura to Pootharekulu', 'Cultural', DATE_ADD(CURDATE(), INTERVAL 18 DAY), '11:00:00', 'Food Court', 'Culinary Club', 200, 0, 20),
('Data Science with Python - Workshop', 'Learn Pandas, NumPy, and ML basics with real projects', 'Workshop', DATE_ADD(CURDATE(), INTERVAL 8 DAY), '14:00:00', 'Computer Lab 301', 'AI Club', 45, 0, 30),
('Full Stack Web Development Bootcamp', 'React, Node.js, MongoDB - Build your portfolio', 'Workshop', DATE_ADD(CURDATE(), INTERVAL 15 DAY), '09:00:00', 'CS Lab 202', 'WebDev Club', 60, 0, 40),
('Smart India Hackathon 2026 - Campus Round', 'Solve real-world problems using technology', 'Hackathon', DATE_ADD(CURDATE(), INTERVAL 20 DAY), '08:00:00', 'Main Auditorium', 'Innovation Cell', 150, 0, 50),
('Cybersecurity Awareness Seminar', 'Learn about ethical hacking, network security, and career paths', 'Seminar', DATE_ADD(CURDATE(), INTERVAL 10 DAY), '11:30:00', 'Conference Hall', 'Cyber Club', 120, 0, 20),
('Placement Drive - Tech Mahindra', 'Campus recruitment drive for final year students', 'Placement', DATE_ADD(CURDATE(), INTERVAL 25 DAY), '09:00:00', 'Placement Cell', 'T&P Cell', 200, 0, 15),
('Yoga & Wellness Retreat', 'Morning yoga, meditation, and wellness workshop', 'Cultural', DATE_ADD(CURDATE(), INTERVAL 7 DAY), '06:30:00', 'Yoga Center', 'Health Club', 80, 0, 25);