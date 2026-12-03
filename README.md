# Django SMS Sender

IT 120 – Integrative Programming and Technologies | Group Assignment

## Project Description and Objectives

Django SMS Sender is a local web application that allows an authorized user to enter a recipient's mobile number, compose a message, and submit it through an external SMS provider. The primary live SMS provider is UniSMS. The application also includes a mock mode for testing without sending actual text messages or using SMS credits.

The project aims to demonstrate Django form processing, external API integration, input validation, error handling, secure credential configuration, and testing of an SMS-sending workflow.

## Group Members and Assigned Responsibilities

| Member | Responsibilities |
| --- | --- |
| Ibhan Calubag | Django project setup, views, URLs, application logic, UniSMS integration, and functional and security testing. |
| Buena Rose Arro | User interface, forms, validation, and user feedback. |
| Ken Avergonzado | Testing, documentation, and demonstration. |

The responsibilities listed above are the group's assigned areas of work, updated to reflect the change of the primary SMS provider. Ibhan handles repository commits and pushes. Each member's actual contributions should be confirmed by the group before final submission.

## Features

- Recipient phone number and message composition form
- Actual SMS sending through the UniSMS API
- Mock SMS mode for credit-free local testing
- International phone number validation and Philippine mobile number validation in UniSMS mode
- Required-field and provider-specific message length validation
- Success and error feedback, including provider rejection and connection errors
- Live character counter and provider-specific message length guidance
- History of the 10 most recent sending attempts, with masked recipient numbers
- Separate simulated, submitted, and failed display labels
- Django CSRF protection and environment-based credential configuration

The original Twilio integration remains available as an optional alternative, but it was not used for the successful live SMS test in this project.

## Technologies

- Python 3.12.5
- Django 5.2.20
- HTML, CSS, and JavaScript
- UniSMS REST API and Requests 2.34.2
- SQLite
- python-dotenv 1.2.4
- Twilio Python SDK 9.13.1 (retained optional integration)

The exact installed Python dependencies are listed in `requirements.txt`, generated using `pip freeze`.

## Project Structure

```text
manage.py
sms_project/          Django project settings and URL configuration
sms_app/              SMS application
  forms.py            Input validation
  views.py            Request handling and SMS workflow
  sms_service.py      UniSMS API integration
  models.py           SMS attempt records
  urls.py             Application routes
  tests.py            Application and security tests
  test_sms_service.py UniSMS service tests
  migrations/         Database migrations
  templates/          HTML interface
  static/             CSS assets
requirements.txt      Python dependencies
.env.example          Safe configuration example
.gitignore            Files excluded from Git
README.md             Project documentation
```

## Installation and Local Setup

Open the project directory in VS Code and run the following commands in PowerShell. Python 3.12.5 was used during testing.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python manage.py migrate
python manage.py check
```

If PowerShell prevents virtual environment activation, the following command permits locally created scripts for the current terminal session only, subject to system policy:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

Set a private `DJANGO_SECRET_KEY` in the local `.env` file. Keep `.env` out of the repository. The example file contains placeholders only.

## Running the Application in Mock Mode

Mock mode is the default and does not send actual SMS messages.

```powershell
$env:SMS_PROVIDER = "mock"
python manage.py runserver 127.0.0.1:8000
```

Open http://127.0.0.1:8000/ in a browser. The interface should display Demo Mode.

## UniSMS Configuration and Live SMS Sending

1. Register or sign in at https://unismsapi.com/.
2. Verify the account and confirm that SMS credits are available.
3. Create an API key in the UniSMS dashboard and copy it privately.
4. Use the available sender ID. The tested account used the default sender ID `Unisoft`.
5. Add the following settings to the local `.env` file, replacing the API key placeholder with your own secret key. Retain the existing Django settings.

```dotenv
SMS_PROVIDER=mock
UNISMS_API_KEY=your_unisms_api_key
UNISMS_SENDER_ID=Unisoft
```

The application authenticates UniSMS API requests using Basic Auth and submits messages to the UniSMS SMS endpoint. See the [official SMS API documentation](https://unismsapi.com/docs/sms).

Stop any running Django server before switching modes. To enable live mode for the current PowerShell session:

```powershell
$env:SMS_PROVIDER = "unisms"
python manage.py runserver 127.0.0.1:8000
```

Open http://127.0.0.1:8000/ and confirm that the page displays Live Mode — Send SMS through UniSMS.

Use an authorized Globe or DITO recipient with the default Unisoft sender. Enter a Philippine mobile number in `+639XXXXXXXXX` format and a message of 10–670 characters. Avoid links; other provider content restrictions may apply. Use a short message for testing to conserve credits. Click Send SMS once and review the feedback and sending history.

To return to mock mode, stop the server with Ctrl+C and run:

```powershell
$env:SMS_PROVIDER = "mock"
```

Restart the server if needed. Environment variables set in PowerShell override the corresponding values loaded from `.env` in that session.

### Optional Twilio Configuration

The original Twilio code is retained. If using it instead, configure a suitable Twilio account and authorized SMS-capable sender number, set `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, and `TWILIO_PHONE_NUMBER` in `.env`, and select `SMS_PROVIDER=twilio`. Follow the provider's applicable restrictions. Twilio was tested with a mocked API response only; actual Twilio delivery was not verified. A messaging service SID is not supported by the current implementation.

## SMS Workflow

1. The user opens the application and enters a recipient number and message.
2. Django validates the submitted fields and checks the configured provider mode.
3. In mock mode, the application records a simulated attempt without contacting an SMS provider.
4. In UniSMS live mode, the application reads the credentials from the environment and submits the validated message through the provider API.
5. The application processes the response, displays appropriate feedback, and records the attempt in SQLite.
6. The recent history displays masked recipient numbers and the recorded submission status. A successful submission is not automatically treated as confirmed delivery.

## Testing Procedures and Results

Keep the application in mock mode for automated testing:

```powershell
$env:SMS_PROVIDER = "mock"
python -m pip check
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 2
```

### Automated Test Results

The final recorded test run completed on December 4, 2026 (Philippine time), with 18 tests passing in 0.572 seconds and no failures. External provider responses in automated tests were mocked; no actual SMS was sent by these tests.

| Test case | Result |
| --- | --- |
| Completely empty POST request | Passed |
| CSRF protection | Passed |
| Empty message rejection | Passed |
| Empty phone number rejection | Passed |
| Invalid phone number rejection | Passed |
| Mock submission without Twilio credentials | Passed |
| Provider-specific character limit display | Passed |
| SMS history privacy and status labels | Passed |
| UniSMS failure feedback | Passed |
| UniSMS invalid input rejection | Passed |
| UniSMS application submission (mocked service) | Passed |
| Twilio submission and provider SID recording (mocked response) | Passed |
| Incorrect UniSMS API credentials | Passed |
| Missing UniSMS API credentials | Passed |
| Network timeout | Passed |
| Provider rejection | Passed |
| Rate limit handling | Passed |
| Successful UniSMS service submission (mocked HTTP response) | Passed |

Additional checks:

| Check | Result |
| --- | --- |
| Dependency compatibility | No broken requirements found |
| Django system check | No issues identified |
| Migration consistency | No changes detected |
| Browser character counter | Correct count of 30/1600 in baseline mock test |
| Browser input validation | Empty recipient, empty message, and invalid number rejected |
| Browser mock sending and history | Simulated submission recorded and displayed |

### Actual SMS Integration Test

A live UniSMS test was performed separately from the automated suite on December 4, 2026 (Philippine time).

| Verification | Observed result |
| --- | --- |
| API account authentication | HTTP 200; account active |
| Provider | UniSMS |
| Sender ID | Unisoft |
| Test message | Hello! This is a test SMS from our IT120 Django project. |
| Application feedback | SMS request submitted successfully |
| Application history | Submitted; initial provider status pending |
| UniSMS dashboard | Sent |
| Physical cellphone reception | Correct message received |
| SMS credits | 10 before test; 9 afterward; 1 used |

The application recorded the initial provider response. The later Sent status was verified in the UniSMS dashboard, and receipt was independently confirmed on the recipient's cellphone. No automatic delivery confirmation is claimed by the application.

## Security and Known Limitations

- Store real API credentials only in the private `.env` file or environment variables. Never commit secrets or reveal them in screenshots or the demonstration video.
- Use only authorized recipients and follow the SMS provider's policies.
- The application uses Django CSRF protection and masks recipient numbers in the history display. Full recipient numbers and messages remain in the local database.
- This is a local academic demonstration application, not a production-ready public service. There is no application-level user access control for the SMS form or history. Keep the development server restricted to localhost and do not share the local database.
- The tested default Unisoft sender supports Globe and DITO, not Smart, TNT, or Sun. Provider restrictions and available credits may limit live sending.
- Live SMS requests consume credits. Mock mode does not.
- The history stores the provider status returned at submission; it does not periodically synchronize delivery status. Check the provider dashboard for later updates. A timeout may leave the actual submission outcome uncertain; check the provider before retrying.
- Twilio remains an optional integration but was not tested with live SMS.
- Django's development server and debug configuration are intended for local development only.

## References

- [Django documentation](https://docs.djangoproject.com/en/5.2/)
- [UniSMS SMS API documentation](https://unismsapi.com/docs/sms)
- [UniSMS student guide](https://unismsapi.com/docs/students)
