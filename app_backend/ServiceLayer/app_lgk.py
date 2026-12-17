from abc import ABC, abstractmethod
from fastmcp.tools import tool
from fastmcp.resources import resource
from email.message import EmailMessage
import smtplib
import asyncio
from datetime import datetime
from dotenv import load_dotenv
import os
from AppUtils import send_mqtt_command
from DatabaseLayer import list_of_logs,list_by_user

load_dotenv()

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
    async def light_blink(self, no_time: int) -> str:
        """Blink the light a specified number of times.

        Args:
            no_time: Number of on/off blink cycles to perform.

        Returns:
            The concrete implementation's response or acknowledgement.
            The firmware normally returns the final device status.

        Raises:
            ValueError: If ``no_time`` is negative or invalid.
            NotImplementedError: If a subclass does not implement this method.

        Note:
            The concrete implementation should publish ``{"BLINK": no_time}``
            to the MQTT light topic. Each cycle lasts approximately 400 ms:
            200 ms on and 200 ms off. The previous light state should be
            restored after blinking.
        """
        raise NotImplementedError
    
    @abstractmethod
    async def on_off_metrics(self, from_time: str, to_time: str):
        """Retrieve light on/off metrics within a requested time range.

        Args:
            from_time: Inclusive start of the reporting period, formatted as
                ``"%d-%m-%Y %H:%M:%S"``.
            to_time: Inclusive end of the reporting period, formatted as
                ``"%d-%m-%Y %H:%M:%S"``.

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

    @abstractmethod
    async def user_list(self, user_name:str):
        """Return the logs associated with the specified user.

        Args:
            user_name: Name of the user whose logs should be listed.
        """
        raise NotImplementedError
    
class Tool(Itool):
    def __init__(self):
        self.SENDER_EMAIL = os.getenv("SENDER_EMAIL")
        self.SMTP_HOST = os.getenv("SMTP_HOST")
        self.SMTP_PORT = int(os.getenv("SMTP_PORT", "1025"))

    @tool()
    async def light_control(self, switch):
        """Publish the requested light state and return the device response."""
        print("[LIGHT CONTROL] used",switch)
        if switch:
            return await send_mqtt_command(str({"LIGHT":"ON"}))
        return await send_mqtt_command(str({"LIGHT":"OFF"}))

    @tool()
    async def light_blink(self, no_time):
        return await send_mqtt_command(str({"BLINK":no_time}))

    @resource("light://status")
    async def light_status(self):
        """Return the status placeholder until device status reporting is wired up."""
        return await send_mqtt_command(str({"LIGHT":"STATUS"}))

    @resource("light://metrics/{from_time}/{to_time}")
    async def on_off_metrics(self, from_time: str, to_time: str):
        date_format = "%d-%m-%Y %H:%M:%S"
        start = datetime.strptime(from_time, date_format)
        end = datetime.strptime(to_time, date_format)
        if start > end:
            raise ValueError("from_time must be earlier than or equal to to_time")
        return await list_of_logs(start, end)

    @resource("light://user_list/{user_name}")
    async def user_list(self, user_name: str):
        return await list_by_user(user_name)
    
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
            await asyncio.to_thread(_send)
            print(f"Email sent to Mailpit at {self.SMTP_HOST}:{self.SMTP_PORT}")
            return True
        except Exception as e:
            print(f"Failed to send email: {e}")
            return False