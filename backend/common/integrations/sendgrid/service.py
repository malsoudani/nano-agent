import webbrowser
from tempfile import NamedTemporaryFile
from types import SimpleNamespace

from jinja2 import Environment, PackageLoader, select_autoescape
from sendgrid import Asm, GroupId, ReplyTo, SendGridAPIClient
from sendgrid.helpers.mail import Mail

from backend.settings import GENERIC_DOMAIN_NAME, SENDGRID_API_KEY, SENDGRID_MOCK_CLIENT


class SendGridMockClient:
    # Used to mock SendGrid events when we don't want to send them
    def send(self, message: Mail) -> SimpleNamespace:
        self.render_email(message.get()["content"][0]["value"])
        return SimpleNamespace(status_code=202)

    @staticmethod
    def render_email(html: str) -> None:
        with NamedTemporaryFile("w", delete=False, suffix=".html") as f:
            url = "file://" + f.name
            f.write(html)

        webbrowser.open_new_tab(url)


class SendGridService:
    def __init__(self):
        self.client = self._get_client()
        self.from_email = f"no-reply@{GENERIC_DOMAIN_NAME}"

    @classmethod
    def factory(cls) -> "SendGridService":
        return cls()

    @staticmethod
    def _get_client():
        if SENDGRID_MOCK_CLIENT:
            return SendGridMockClient()

        api_key = SENDGRID_API_KEY

        return SendGridAPIClient(api_key)

    def get_html_content(self, template_filename: str, **context) -> str:
        env = Environment(
            loader=PackageLoader("backend.common.integrations.sendgrid", "templates"),
            autoescape=select_autoescape(["html", "xml"]),
        )
        template = env.get_template(template_filename)
        html_content = template.render(context)

        if SENDGRID_MOCK_CLIENT:
            self.client.render_email(html_content)

        return html_content

    def send_email(
        self,
        *,
        to_emails: list[str],
        subject: str,
        template_filename: str,
        from_email: str | None,
        reply_to: str | None,
        subscription_group_id: int | None,
        **context,
    ) -> int:
        html_content = self.get_html_content(template_filename, **context)
        message = Mail(
            from_email=self.from_email if not from_email else from_email,
            to_emails=to_emails,
            subject=subject,
            html_content=html_content,
        )

        if subscription_group_id:
            message.asm = Asm(group_id=GroupId(subscription_group_id))

        if reply_to:
            message.reply_to = ReplyTo(email=reply_to)

        response = self.client.send(message)

        return response.status_code
