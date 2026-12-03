from abc import ABC, abstractmethod
from fastmcp.tools import tool
from fastmcp.resources import resource
from email.message import EmailMessage
import smtplib
import asyncio
from dotenv import load_dotenv
import os

load_dotenv

class Itool(ABC):
    """Abstract contract for light, metrics, and email operations.

    Concrete implementations must override every method in this interface.
    These methods are asynchronous and may communicate with external systems
    such as MQTT, a database, or an SMTP server.
    """

    @abstractmethod
    async def light_control(self, switch: bool):
        """Change the light state.

        Args:
            switch: ``True`` turns the light on; ``False`` turns it off.

        Returns:
            The implementation-specific result indicating whether the command
            was accepted and/or completed.

        Raises:
            NotImplementedError: Always raised unless a subclass provides an
                implementation.
        """
        raise NotImplementedError

    @abstractmethod
    async def light_status(self):
        """Get the current status of the light.

        Returns:
            The implementation-specific light status. The concrete
            implementation must define the exact status format.

        Raises:
            NotImplementedError: Always raised unless a subclass provides an
                implementation.
        """
        raise NotImplementedError

    @abstractmethod
    async def on_off_metrics(self, from_time: str, to_time: str):
        """Retrieve light on/off metrics within a requested time range.

        Args:
            from_time: Inclusive start of the reporting period. The concrete
                implementation should document the accepted date/time format.
            to_time: Inclusive end of the reporting period. The concrete
                implementation should document the accepted date/time format.

        Returns:
            The implementation-specific metrics, typically grouped by
            on/off events or time intervals.

        Raises:
            ValueError: If the implementation rejects malformed or
                out-of-order time boundaries.
            NotImplementedError: Always raised unless a subclass provides an
                implementation.
        """
        raise NotImplementedError

    @abstractmethod
    async def mail_tool(self, to_mail: str, subject: str, context: str):
        """Send an email through the configured mail provider.

        Args:
            to_mail: Recipient email address.
            subject: Email subject line.
            context: Email body content. The concrete implementation determines
                whether this value is plain text or HTML.

        Returns:
            The implementation-specific delivery result.

        Raises:
            ValueError: If the recipient or required message fields are invalid.
            NotImplementedError: Always raised unless a subclass provides an
                implementation.
        """
        raise NotImplementedError
    
    @abstractmethod
    async def send_html_email(self,
                              recipient: str,
                              subject: str,
                              html_content: str,
                              ) -> bool:
        """Send an HTML email to a single recipient via the configured SMTP server.

    Args:
        recipient: Target email address of the recipient.
        subject: Subject line of the email.
        html_content: Raw HTML body sent as the email content.

    Returns:
        ``True`` if the email was sent successfully, ``False`` otherwise.
        """
        raise NotImplementedError
    
class Tool(Itool):
    def __init__(self):
        self.SENDER_EMAIL = os.getenv("SENDER_EMAIL")
        self.SMTP_HOST = os.getenv("SMTP_HOST")
        self.SMTP_PORT = os.getenv("SMTP_PORT")

    @tool()
    async def light_control(self, switch):
        print("[LIGHT CONTROL] used",switch)
        return {"STATUS":switch}

    @resource("light://status")
    async def light_status(self):
        return {"STATUS": "IN IMPLIMENTATION"}

    @resource("light://metrics/{from_time}/{to_time}")
    async def on_off_metrics(self, from_time, to_time):
        return [from_time,to_time,"IN IMPLIMENTATION"]

    @tool()
    async def mail_tool(self, to_mail, subject, context):
        return True

    @tool()
    async def send_html_email(self,
                              recipient: str,
                              subject: str,
                              html_content: str,
                              ) -> bool:
        message = EmailMessage()
        message["From"] = self.SENDER_EMAIL
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(html_content, subtype="html")

        def _send() -> None:
            with smtplib.SMTP(self.SMTP_HOST, self.SMTP_PORT) as server:
                server.send_message(message)

        try:
            # smtplib is blocking, so run it in a thread to keep the event loop free.
            await asyncio.to_thread(_send)
            print(f"Email sent to Mailpit at {self.SMTP_HOST}:{self.SMTP_PORT}")
            return True
        except Exception as e:
            print(f"Failed to send email: {e}")
            return False