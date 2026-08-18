import os
import jwt

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.ml.chatbot import ChatbotAgent, GraphBuilderAgent, ReportGeneratorAgent  # updated: no longer imports graph_builder singleton — by aaryan
from app.models.schema import EmployeeReport, User
from app.socket import manager
from app.utils.db import SessionLocal  # updated: create DB session per WebSocket connection — by aaryan

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"

router = APIRouter()


@router.websocket("/{user_id}")
async def chat(websocket: WebSocket, user_id: str):
    print(f"DEBUG: chat websocket route called for user_id={user_id}")
    # WebSocket auth: validate JWT from query parameter — by aaryan
    token = websocket.query_params.get("token")
    if token:
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
            print(f"DEBUG: Invalid token, closing")
            await websocket.close(code=4001, reason="Invalid or expired token")
            return
    # If no token provided, still allow connection for backwards compatibility
    # but log a warning — by aaryan
    print("DEBUG: Calling manager.connect")
    # If no token provided, still allow connection for backwards compatibility
    # but log a warning — by aaryan

    from fastapi.concurrency import run_in_threadpool
    await manager.connect(websocket, user_id)

    # Create a per-request DB session and GraphBuilderAgent — by aaryan
    db = SessionLocal()
    try:
        graph_builder = GraphBuilderAgent(db)  # migrated: uses DB queries instead of CSVs — by aaryan
        knowledge_graph, issues = graph_builder.run(user_id)
        agent = ChatbotAgent()
        report_generator = ReportGeneratorAgent()
        greeting = await run_in_threadpool(agent.start_conversation, issues)
        await manager.send_message(greeting, user_id)

        print(f"Found {len(issues)} potential issues for Employee {user_id}")
        print("Starting interactive conversation...\n")

        conversation_complete = False

        while not conversation_complete:
            print("Waiting for user input...")
            data = await websocket.receive_text()
            await manager.send_thinking(user_id)
            
            import json
            try:
                parsed_data = json.loads(data)
                user_msg = parsed_data.get("content", data)
            except (json.JSONDecodeError, TypeError):
                user_msg = data
            
            if user_msg.strip().lower() == "/exit":
                # User requested early exit — mark all issues as explored to trigger closing sequence
                for issue in agent.explored_issues.values():
                    issue["explored"] = True
                agent.current_issue_index = len(agent.current_issues)
            else:
                agent.conversation.append({"role": "user", "content": user_msg})
                analysis = await run_in_threadpool(
                    agent.analyze_response, user_msg, agent.conversation[-6:]
                )

                if agent.current_issue_index < len(agent.current_issues):
                    current_issue = agent.current_issues[agent.current_issue_index]
                    depth_val = analysis.get("SUFFICIENT_DEPTH", "no")
                    sufficient_depth = (
                        isinstance(depth_val, str) and depth_val.lower() == "yes"
                    )

                    if sufficient_depth or agent.follow_up_count >= agent.max_follow_ups:
                        # Mark current issue as explored
                        if current_issue:
                            agent.explored_issues[current_issue["type"]]["explored"] = True

                        # Move to next issue
                        agent.current_issue_index += 1
                        agent.follow_up_count = 0
                    else:
                        # Continue with follow-up questions on current issue
                        agent.follow_up_count += 1

            # Check if all issues have been explored
            all_explored = all(
                data["explored"] for data in agent.explored_issues.values()
            )
            if all_explored or agent.current_issue_index >= len(agent.current_issues):

                # Generate solutions based on the conversation (NEW)
                solutions = agent.generate_solution_summary()

                # Create a helpful closing message with solutions
                closing_message = f"""Thank you for sharing your thoughts and experiences. Based on our conversation, I have some suggestions that might help:

{solutions}

I hope these recommendations are helpful. Your feedback is valuable and will help us create better workplace solutions."""

                agent.conversation.append(
                    {"role": "assistant", "content": closing_message}
                )
                # print(f"Assistant: {closing_message}")
                await manager.send_message(closing_message, user_id)

                # Generate and save report after conversation is complete
                print("Generating final report...")
                report = await run_in_threadpool(
                    report_generator.run,
                    user_id, 
                    knowledge_graph, 
                    issues, 
                    agent.conversation
                )
                print(f"Successfully generated report for employee {user_id}")
                intervention = await run_in_threadpool(report_generator.get_hr_intervention, report, agent.conversation)

                # Save report to database — using the existing per-request session — by aaryan
                try:
                    # Create consolidated report data
                    report_data = {
                        "full_report": report,
                        "conversation_summary": {
                            "issues_discussed": list(agent.explored_issues.keys()),
                            "root_causes": agent.root_causes,
                            "themes": list(agent.themes),
                        },
                        "recommendations": [
                            solution
                            for issue_solutions in agent.potential_solutions.values()
                            for solution in issue_solutions
                        ],
                        "metrics": {
                            "vibe_trend": knowledge_graph.nodes[f"{user_id}_vibe"][
                                "trend"
                            ],
                            "performance_rating": knowledge_graph.nodes.get(
                                f"{user_id}_performance", {}
                            ).get("rating"),
                            "avg_work_hours": knowledge_graph.nodes.get(
                                f"{user_id}_activity", {}
                            ).get("avg_work_hours"),
                        },
                        "hr_intervention": intervention,
                    }

                    user = db.query(User).filter(User.employee_id == user_id).first()
                    if not user:
                        user = User(
                            employee_id=user_id,
                            email=f"{user_id}@email.com",
                            password="demo",
                            employee_name=f"User {user_id}"
                        )
                        db.add(user)
                        db.commit()

                    if intervention.get("urgent_action_required", False):
                        user.escalated = True
                        db.add(user)
                        db.commit()
                        db.refresh(user)
                        await manager.send_escalation(user_id)

                    # Create new report entry
                    db_report = EmployeeReport(
                        employee_id=user_id, report_content=report_data
                    )

                    db.add(db_report)
                    db.commit()
                    print(f"Report saved to database for employee {user_id}")

                except Exception as e:
                    print(f"Error saving report to database: {e}")

                conversation_complete = True
                print("Conversation complete. All issues explored.")
                await manager.send_message(
                    "Thank you for our conversation today. Take care,and remember I'm here whenever you need support",
                    user_id,
                )
            else:
                # Generate next question based on updated conversation history
                next_question = agent.generate_question(agent.conversation[-6:])

                # Add to conversation
                agent.conversation.append(
                    {"role": "assistant", "content": next_question}
                )
                # print(f"Assistant: {next_question}")
                await manager.send_message(next_question, user_id)

            # await manager.send_message("Heyyy, how's it going?", user_id)
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
        print(f"User {user_id} disconnected")
    except Exception as e:
        print(f"UNHANDLED EXCEPTION IN WEBSOCKET: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()  # always close the DB session — by aaryan
