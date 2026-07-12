-- Create a User
INSERT INTO Users (username) VALUES ('SystemEngineer99');

-- Create a Deck for User #1
INSERT INTO Decks (user_id, deck_name) VALUES (1, 'C++ Pointers & Memory');

-- Create Cards for Deck #1
INSERT INTO Cards (deck_id, front_text, back_text) 
VALUES 
(1, 'What is a memory leak?', 'When dynamically allocated memory is not freed.'),
(1, 'What does std::unique_ptr do?', 'Ensures strict single ownership of a pointer.');




-- below this is just the verification of the table formed
SELECT Users.username, Decks.deck_name, Cards.front_text, Cards.back_text
FROM Users
JOIN Decks ON Users.id = Decks.user_id
JOIN Cards ON Decks.id = Cards.deck_id;