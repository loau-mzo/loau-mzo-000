# ContentGenBot

ContentGenBot is an intelligent Telegram bot for automatic content creation and scheduling for channels, powered by the Groq AI API.

## Features

-   **AI Content Generation**: Automatically generates content for various topics using the Groq API.
-   **Channel Management**: Allows users to add and manage multiple Telegram channels.
-   **Flexible Scheduling**: Users can schedule posts for specific days and times.
-   **Admin Panel**: A comprehensive admin panel to manage users, channels, and bot settings.
-   **User Approval System**: Admins can approve or reject new users.
-   **Broadcast System**: Admins can broadcast messages to all users.
-   **Backup and Restore**: Admins can create and restore backups of the bot's data.

## Setup and Deployment

### 1. Prerequisites

-   Python 3.8+
-   A Telegram Bot Token from [BotFather](https://t.me/BotFather)
-   A Groq API Key from [Groq](https://console.groq.com/keys)

### 2. Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/your-username/ContentGenBot.git
    cd ContentGenBot
    ```

2.  **Create a virtual environment (recommended):**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows, use `venv\Scripts\activate`
    ```

3.  **Install the dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

### 3. Configuration

1.  **Set up your environment variables.** Create a `.env` file in the root directory by copying the example file:
    ```bash
    cp .env.example .env
    ```
    Then, edit the `.env` file and add your secret keys:
    ```
    BOT_TOKEN="your_telegram_bot_token"
    GROQ_API_KEY="your_groq_api_key"
    ```

2.  **Review the `config.json` file** and customize the bot's settings as needed. Here you can change the admin user ID, welcome message, content prompts, and other options.

### 4. Running the Bot

Once you have completed the setup and configuration, you can run the bot with the following command:

```bash
python main.py
```

The bot should now be running and responding to messages on Telegram.

## Contributing

Contributions are welcome! Please feel free to submit a pull request or open an issue for any bugs or feature requests.
