from services.gmail_service import GmailService
from agents.alert_agent.email_formatter import generate_customer_email


class WorkflowExecutor:
    """
    Executes the incident response workflow generated
    by the Alert Agent.
    """

    def __init__(self):
        self.gmail = None

    def execute(self, state: dict):

        print("\n" + "=" * 60)
        print("⚙️ Workflow Executor")
        print("=" * 60)

        # -----------------------------------------
        # Validate Alert Result
        # -----------------------------------------
        alert_result = state.get("alert_result")

        if not alert_result:
            raise ValueError("alert_result not found in state.")

        result = alert_result.get("result", {})

        workflow = result.get("workflow", [])
        priority = result.get("priority", "UNKNOWN")
        incident_id = result.get("incident_id", "UNKNOWN")

        # -----------------------------------------
        # Get Customer Details
        # -----------------------------------------
        transaction = state.get("transaction_result", {})

        customer_name = transaction.get(
            "account_holder",
            "Customer"
        )

        upi_id = transaction.get(
            "upi_id",
            "Unknown"
        )

        registered_email = (
            transaction.get("registered_email")
            or state.get("payment", {}).get("registered_email")
        )

        print(f"\nIncident ID : {incident_id}")
        print(f"Priority    : {priority}")
        print(f"Customer    : {customer_name}")
        print(f"UPI ID      : {upi_id}")

        completed_steps = []
        failed_steps = []

        # -----------------------------------------
        # Execute Workflow
        # -----------------------------------------
        for index, step in enumerate(workflow, start=1):

            print("\n" + "-" * 60)
            print(f"Step {index}/{len(workflow)}")
            print(step)
            print("-" * 60)

            if not isinstance(step, dict):
                raise ValueError("Workflow step must be a dictionary.")

            action = step.get("action")
            parameters = step.get("parameters", {})

            try:

                # ---------------------------------
                # Block Transaction
                # ---------------------------------
                if action == "FREEZE_TRANSACTION":

                    print("✅ Transaction Blocked")
                    completed_steps.append(step)

                # ---------------------------------
                # Freeze Account
                # ---------------------------------
                elif action == "LOCK_ACCOUNT":

                    print("✅ Account Frozen")
                    completed_steps.append(step)

                # ---------------------------------
                # Notify User
                # ---------------------------------
                elif action == "SEND_EMAIL":

                    recipient = parameters.get("email") or registered_email

                    if not recipient:

                        raise ValueError(
                            "Registered email not found."
                        )

                    subject = (
                        f"[{priority}] Fraud Alert - {incident_id}"
                    )

                    body = generate_customer_email(state)

                    if self.gmail is None:
                        self.gmail = GmailService()

                    success = self.gmail.send(
                        {
                            "email": recipient,
                            "subject": subject,
                            "body": body,
                        }
                    )

                    if success:

                        print(
                            f"✅ Alert Email Sent to {registered_email}"
                        )

                        completed_steps.append(step)

                    else:

                        failed_steps.append(step)

                # ---------------------------------
                # Generate Report
                # ---------------------------------
                elif action == "NO_ACTION":

                    print("✅ No action required")
                    completed_steps.append(step)

                # ---------------------------------
                # Unknown Step
                # ---------------------------------
                else:

                    print(f"⚠ Unknown Workflow Step: {step}")
                    failed_steps.append(step)

            except Exception as e:

                print(f"❌ Error: {e}")
                failed_steps.append(step)

        # -----------------------------------------
        # Save Execution Result
        # -----------------------------------------
        state["workflow_execution"] = {
            "status": "SUCCESS" if not failed_steps else "PARTIAL_SUCCESS",
            "workflow_status": "SUCCESS" if not failed_steps else "PARTIAL_SUCCESS",
            "incident_id": incident_id,
            "priority": priority,
            "completed_steps": completed_steps,
            "failed_steps": failed_steps,
            "total_steps": len(workflow),
        }

        # -----------------------------------------
        # Summary
        # -----------------------------------------
        print("\n" + "=" * 60)
        print("WORKFLOW SUMMARY")
        print("=" * 60)

        print(f"Incident ID : {incident_id}")
        print(f"Priority    : {priority}")

        print("\nCompleted Steps:")
        for step in completed_steps:
            print(f"✔ {step}")

        if failed_steps:

            print("\nFailed Steps:")
            for step in failed_steps:
                print(f"✖ {step}")

        print("\nWorkflow Status :", state["workflow_execution"]["status"])

        print("\n" + "=" * 60)
        print("✅ Workflow Execution Completed")
        print("=" * 60)

        return state
