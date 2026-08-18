import json
from collections import Counter

import networkx as nx
from sqlalchemy.orm import Session

from app.utils.llm_client import generate_chat_completion

from app.models.schema import (  # migrated: query DB instead of CSVs — by aaryan
    ActivityTrackerDataset,
    LeaveDataset,
    OnboardingDataset,
    PerformanceDataset,
    RewardsDataset,
    VibeMeterDataset,
)


# Define the state schema - add a get method to make it dict-like
class AgentState:
    def __init__(self):
        self.employee_id = None
        self.knowledge_graph = None
        self.issues = []
        self.conversation_history = []
        self.recommendations = []
        self.report = None

    # Add a get method to make it dict-like
    def get(self, key, default=None):
        return getattr(self, key, default)


# 1. Graph Builder Agent — migrated: queries PostgreSQL instead of CSV DataFrames — by aaryan
class GraphBuilderAgent:
    def __init__(self, db: Session):
        """Accept a SQLAlchemy session instead of DataFrames — by aaryan"""
        self.db = db

    def build_knowledge_graph(self, employee_id):
        # Create an empty graph
        G = nx.Graph()

        # Add employee node
        G.add_node(employee_id, type="employee")

        # Process VibeMeter data — migrated from DataFrame to DB query — by aaryan
        vibe_records = (
            self.db.query(VibeMeterDataset)
            .filter(VibeMeterDataset.employee_id == employee_id)
            .order_by(VibeMeterDataset.response_date)
            .all()
        )
        vibe_scores = [r.vibe_score for r in vibe_records]

        # Calculate vibe trend
        vibe_trend = "stable"
        if len(vibe_scores) > 3:
            recent_vibes = vibe_scores[-3:]
            if all(
                recent_vibes[i] < recent_vibes[i - 1]
                for i in range(1, len(recent_vibes))
            ):
                vibe_trend = "declining"
            elif all(
                recent_vibes[i] > recent_vibes[i - 1]
                for i in range(1, len(recent_vibes))
            ):
                vibe_trend = "improving"

        # Add vibe node
        G.add_node(
            f"{employee_id}_vibe", type="vibe", scores=vibe_scores, trend=vibe_trend
        )
        G.add_edge(employee_id, f"{employee_id}_vibe", relation="has_vibe")

        # Process Activity data — migrated from DataFrame to DB query — by aaryan
        activity_records = (
            self.db.query(ActivityTrackerDataset)
            .filter(ActivityTrackerDataset.employee_id == employee_id)
            .order_by(ActivityTrackerDataset.date.desc())
            .limit(10)
            .all()
        )

        if activity_records:
            avg_work_hours = sum(r.work_hours for r in activity_records) / len(activity_records)
            avg_messages = sum(r.teams_messages_sent for r in activity_records) / len(activity_records)
            avg_emails = sum(r.emails_sent for r in activity_records) / len(activity_records)
            avg_meetings = sum(r.meetings_attended for r in activity_records) / len(activity_records)

            # Add activity node
            G.add_node(
                f"{employee_id}_activity",
                type="activity",
                avg_work_hours=avg_work_hours,
                avg_messages=avg_messages,
                avg_emails=avg_emails,
                avg_meetings=avg_meetings,
            )
            G.add_edge(employee_id, f"{employee_id}_activity", relation="has_activity")

        # Process Leave data — migrated from DataFrame to DB query — by aaryan
        leave_records = (
            self.db.query(LeaveDataset)
            .filter(LeaveDataset.employee_id == employee_id)
            .all()
        )

        if leave_records:
            leave_count = len(leave_records)
            leave_days_total = sum(r.leave_days for r in leave_records)
            leave_types = dict(Counter(r.leave_type for r in leave_records))

            # Add leave node
            G.add_node(
                f"{employee_id}_leave",
                type="leave",
                leave_count=leave_count,
                leave_days_total=leave_days_total,
                leave_types=leave_types,
            )
            G.add_edge(employee_id, f"{employee_id}_leave", relation="has_leave")

        # Process Performance data — migrated from DataFrame to DB query — by aaryan
        recent_performance = (
            self.db.query(PerformanceDataset)
            .filter(PerformanceDataset.employee_id == employee_id)
            .order_by(PerformanceDataset.review_period.desc())
            .first()
        )

        if recent_performance:
            rating = recent_performance.performance_rating
            feedback = recent_performance.manager_feedback
            promotion = "Yes" if recent_performance.promotion_consideration else "No"

            # Add performance node
            G.add_node(
                f"{employee_id}_performance",
                type="performance",
                rating=rating,
                feedback=feedback,
                promotion=promotion,
            )
            G.add_edge(
                employee_id, f"{employee_id}_performance", relation="has_performance"
            )

        # Process Rewards data — migrated from DataFrame to DB query — by aaryan
        reward_records = (
            self.db.query(RewardsDataset)
            .filter(RewardsDataset.employee_id == employee_id)
            .all()
        )

        if reward_records:
            reward_count = len(reward_records)
            reward_types = dict(Counter(r.award_type for r in reward_records))
            rewards_points = sum(r.reward_points for r in reward_records)

            # Add rewards node
            G.add_node(
                f"{employee_id}_rewards",
                type="rewards",
                reward_count=reward_count,
                reward_types=reward_types,
                rewards_points=rewards_points,
            )
            G.add_edge(employee_id, f"{employee_id}_rewards", relation="has_rewards")

        # Process Onboarding data — migrated from DataFrame to DB query — by aaryan
        onboarding_record = (
            self.db.query(OnboardingDataset)
            .filter(OnboardingDataset.employee_id == employee_id)
            .first()
        )

        if onboarding_record:
            joining_date = onboarding_record.joining_date
            feedback = onboarding_record.onboarding_feedback
            mentor = onboarding_record.mentor_assigned
            training = "No" if not onboarding_record.initial_training_completed else "Yes"

            # Add onboarding node
            G.add_node(
                f"{employee_id}_onboarding",
                type="onboarding",
                joining_date=joining_date,
                feedback=feedback,
                mentor=mentor,
                training=training,
            )
            G.add_edge(
                employee_id, f"{employee_id}_onboarding", relation="has_onboarding"
            )

        return G

    def identify_issues(self, G, employee_id):
        issues = []

        # Check for vibe issues
        if f"{employee_id}_vibe" in G.nodes:
            vibe_node = G.nodes[f"{employee_id}_vibe"]
            if vibe_node["trend"] == "declining":
                issues.append(
                    {
                        "type": "vibe",
                        "severity": "high",
                        "description": "Declining vibe scores in recent surveys",
                    }
                )

            # Check for consistently low vibe scores
            vibe_scores = vibe_node["scores"]
            if vibe_scores and sum(s < 5 for s in vibe_scores) / len(vibe_scores) > 0.5:
                issues.append(
                    {
                        "type": "vibe",
                        "severity": "high",
                        "description": "Consistently low vibe scores (below 5)",
                    }
                )

        # Check for workload issues
        if f"{employee_id}_activity" in G.nodes:
            activity_node = G.nodes[f"{employee_id}_activity"]
            if activity_node["avg_work_hours"] > 9:
                issues.append(
                    {
                        "type": "workload",
                        "severity": "medium",
                        "description": f'High average working hours: {activity_node["avg_work_hours"]:.1f} hours',
                    }
                )
            if activity_node["avg_meetings"] > 5:
                issues.append(
                    {
                        "type": "workload",
                        "severity": "medium",
                        "description": f'High number of meetings: {activity_node["avg_meetings"]:.1f} per day',
                    }
                )

        # Check for performance issues
        if f"{employee_id}_performance" in G.nodes:
            performance_node = G.nodes[f"{employee_id}_performance"]
            if performance_node["rating"] < 3:
                issues.append(
                    {
                        "type": "performance",
                        "severity": "high",
                        "description": f'Low performance rating: {performance_node["rating"]}',
                    }
                )
            if performance_node["promotion"] == "No":
                issues.append(
                    {
                        "type": "career",
                        "severity": "medium",
                        "description": "Not considered for promotion",
                    }
                )

        # Check for reward issues
        if (
            f"{employee_id}_rewards" in G.nodes
            and f"{employee_id}_performance" in G.nodes
        ):
            rewards_node = G.nodes[f"{employee_id}_rewards"]
            performance_node = G.nodes[f"{employee_id}_performance"]

            if performance_node["rating"] >= 4 and rewards_node["reward_count"] == 0:
                issues.append(
                    {
                        "type": "recognition",
                        "severity": "medium",
                        "description": "High performer with no rewards",
                    }
                )

        # Check for leave patterns
        if f"{employee_id}_leave" in G.nodes:
            leave_node = G.nodes[f"{employee_id}_leave"]
            if leave_node["leave_count"] > 10:
                issues.append(
                    {
                        "type": "attendance",
                        "severity": "medium",
                        "description": f'High leave count: {leave_node["leave_count"]} instances',
                    }
                )

            # Check for frequent sick leaves
            leave_types = leave_node.get("leave_types", {})
            sick_leaves = leave_types.get("Sick", 0)
            if sick_leaves > 5:
                issues.append(
                    {
                        "type": "health",
                        "severity": "medium",
                        "description": f"Frequent sick leaves: {sick_leaves} instances",
                    }
                )

        # Check for onboarding issues
        if f"{employee_id}_onboarding" in G.nodes:
            onboarding_node = G.nodes[f"{employee_id}_onboarding"]

            if onboarding_node["training"] == "No":
                issues.append(
                    {
                        "type": "training",
                        "severity": "low",
                        "description": "Initial training not completed",
                    }
                )

            if "negative" in str(onboarding_node["feedback"]).lower():
                issues.append(
                    {
                        "type": "onboarding",
                        "severity": "medium",
                        "description": "Negative onboarding feedback",
                    }
                )

        return issues

    def run(self, employee_id):
        # Build knowledge graph
        G = self.build_knowledge_graph(employee_id)

        # Identify potential issues
        issues = self.identify_issues(G, employee_id)

        return G, issues


# Enhanced ChatbotAgent with intelligent question generation and response analysis
class ChatbotAgent:
    def __init__(self):
        # Base templates revised to reference specific data fields from datasets
        self.question_templates = {
            "vibe": "I noticed your recent vibe scores in our surveys show {issue_description}. What workplace factors might be affecting this?",
            "workload": "Your activity data shows {issue_description}. How is this affecting your work-life balance?",
            "performance": "In your last performance review, {issue_description}. What obstacles are you facing in meeting your goals?",
            "career": "According to your records, {issue_description}. What do you feel is limiting your career progression here?",
            "recognition": "Looking at your rewards history, {issue_description}. How does the recognition system affect your motivation?",
            "attendance": "Your leave records show {issue_description}. What workplace factors influence your attendance patterns?",
            "health": "Your sick leave data indicates {issue_description}. Are there workplace conditions affecting your wellbeing?",
            "training": "Records show {issue_description} regarding your initial training. What additional training would be valuable?",
            "onboarding": "Your onboarding records indicate {issue_description}. How could we have improved your initial experience?",
        }

        self.conversation = []
        self.current_issues = []
        self.explored_issues = {}  # Track issues and their identified root causes
        self.current_issue_index = 0
        self.follow_up_count = 0
        self.max_follow_ups = 3

        # Track identified root causes
        self.root_causes = {}
        # Track themes across issues
        self.themes = set()
        # Track potential solutions for issues
        self.potential_solutions = {}

    def start_conversation(self, issues):
        """Initialize a new conversation focused on discovering root causes and providing solutions"""
        self.conversation = []
        # Sort issues by severity
        self.current_issues = sorted(
            issues, key=lambda x: {"high": 0, "medium": 1, "low": 2}[x["severity"]]
        )

        self.explored_issues = {
            issue["type"]: {"explored": False, "root_causes": []}
            for issue in self.current_issues
        }
        self.current_issue_index = 0
        self.follow_up_count = 0
        self.root_causes = {}
        self.themes = set()
        self.potential_solutions = {}  # New: track potential solutions for issues

        # Create a comprehensive system prompt that includes all issues
        issue_context = ""
        for issue in self.current_issues:
            issue_context += f"- {issue['type'].capitalize()}: {issue['description']}\n"

        # Generate supportive, solution-oriented greeting
        greeting_prompt = f"""
        You are a supportive, solution-oriented HR chatbot having a conversation with an employee.

        The employee has these potential areas to discuss:
        {issue_context}

        Generate a warm, empathetic greeting that:
        1. Welcomes the employee and expresses genuine interest in helping them
        2. Mentions you're here to understand their challenges AND find solutions together
        3. Conveys a supportive, problem-solving attitude
        4. Notes they can type /exit anytime to end the conversation

        The greeting should be friendly, supportive and under 3 sentences.
        """

        try:
            response_text = generate_chat_completion(
                messages=[{"role": "user", "content": greeting_prompt}]
            )
            greeting = (
                response_text.strip()
                if response_text
                else "Hi there! I'm here to chat about how things are going and find solutions that can help improve your work experience. You can type /exit anytime to end our conversation."
            )
        except Exception as e:
            print(f"Error generating greeting: {e}")
            greeting = "Hi there! I'm here to chat about how things are going and find solutions that can help improve your work experience. You can type /exit anytime to end our conversation."

        self.conversation.append({"role": "assistant", "content": greeting})

        return greeting

    def generate_question(self, conversation_history=None):
        """Generate a helpful, solution-oriented question that's concise"""
        if conversation_history is None:
            conversation_history = []

        # Convert conversation history to a readable format for the prompt
        history_text = ""
        if conversation_history:
            history_text = "\n".join(
                [
                    f"{msg['role']}: {msg['content']}"
                    for msg in conversation_history[-3:]
                ]
            )

        # Get information about current and unexplored issues
        current_issue = (
            self.current_issues[self.current_issue_index]
            if self.current_issue_index < len(self.current_issues)
            else None
        )
        unexplored_issues = [
            issue
            for issue in self.current_issues
            if not self.explored_issues[issue["type"]]["explored"]
        ]

        # Create a context-aware prompt that emphasizes helpfulness and brevity
        if not history_text:
            # First question - start with high priority issue
            issue_type = current_issue["type"]
            issue_description = current_issue["description"]

            prompt = f"""
            You're a supportive, solution-oriented HR chatbot starting a conversation about {issue_type} ({issue_description}).

            Generate a brief, helpful question that:
            1. Is under 15 words but shows genuine interest in helping
            2. Feels natural and empathetic
            3. Encourages them to share challenges so you can help find solutions
            4. Doesn't directly state that you identified an issue

            Write only the question itself, with no additional text.
            """
        else:
            # Follow-up or transition question
            prompt = f"""
            You're a supportive, solution-oriented HR chatbot continuing a conversation.

            RECENT CONVERSATION:
            {history_text}

            UNEXPLORED ISSUES: {[f"{i['type']}: {i['description']}" for i in unexplored_issues[:2]]}

            Generate a brief, helpful follow-up question that:
            1. Is under 15 words but shows genuine interest in helping solve their issues
            2. Naturally builds on their last response
            3. Explores potential solutions or ways you can help them
            4. Makes them feel supported and understood

            Write only the question itself, with no additional text.
            """

        try:
            response_text = generate_chat_completion(
                messages=[{"role": "user", "content": prompt}]
            )
            return response_text.strip()
        except Exception as e:
            print(f"Error generating question: {e}")
            # Fallback to a simple but helpful question
            return "How can I help with this challenge you're facing?"

    def analyze_response(self, user_input, recent_conversation):
        """
        Analyze user response to identify root causes, themes, potential solutions
        """
        # Convert recent conversation to text for the prompt
        conversation_text = "\n".join(
            [f"{msg['role']}: {msg['content']}" for msg in recent_conversation]
        )

        # Get the current issue and all issues
        current_issue = (
            self.current_issues[self.current_issue_index]
            if self.current_issue_index < len(self.current_issues)
            else None
        )
        all_issues_text = "\n".join(
            [
                f"- {issue['type']}: {issue['description']}"
                for issue in self.current_issues
            ]
        )

        # Prepare prompt for analysis that includes solutions
        analysis_prompt = f"""
        You are an HR analytics expert analyzing an employee's response about workplace issues.

        CURRENT CONVERSATION:
        {conversation_text}

        POTENTIAL ISSUES:
        {all_issues_text}

        CURRENTLY FOCUSED ISSUE: {current_issue['type'] if current_issue else 'None'} - {current_issue['description'] if current_issue else ''}

        Based on the employee's latest response, analyze:

        1. ROOT_CAUSES: What specific root causes did they mention for any issues? (Map issue types to lists of causes)
        2. THEMES: What broader themes emerged (work-life balance, communication, etc.)?
        3. POTENTIAL_SOLUTIONS: What specific solutions could help address the issues mentioned? (Map issue types to lists of solutions)
        4. SUFFICIENT_DEPTH: Has the current issue been explored sufficiently? (yes/no)
        5. SENTIMENT: What's the employee's sentiment about each issue mentioned? (Map issue types to sentiment)

        Format your response as JSON with these 5 keys.
        """

        try:
            analysis_text = generate_chat_completion(
                messages=[{"role": "user", "content": analysis_prompt}],
                response_format_json=True
            )

            # Clean and parse the response (just in case)
            analysis_text = (
                analysis_text.replace("```json", "").replace("```", "").strip()
            )

            try:
                analysis = json.loads(analysis_text)

                # Update root causes based on analysis - with type checking
                if "ROOT_CAUSES" in analysis and isinstance(
                    analysis["ROOT_CAUSES"], dict
                ):
                    for issue_type, causes in analysis["ROOT_CAUSES"].items():
                        if issue_type not in self.root_causes:
                            self.root_causes[issue_type] = []

                        # If causes is a list, extend our list with it
                        if isinstance(causes, list):
                            for cause in causes:
                                if cause not in self.root_causes[issue_type]:
                                    self.root_causes[issue_type].append(cause)
                        # If it's a string, add it as a single cause
                        elif isinstance(causes, str):
                            if causes not in self.root_causes[issue_type]:
                                self.root_causes[issue_type].append(causes)

                # Update themes - with type checking
                if "THEMES" in analysis and isinstance(analysis["THEMES"], list):
                    for theme in analysis["THEMES"]:
                        self.themes.add(theme)

                # Store potential solutions - with type checking
                if "POTENTIAL_SOLUTIONS" in analysis and isinstance(
                    analysis["POTENTIAL_SOLUTIONS"], dict
                ):
                    for issue_type, solutions in analysis[
                        "POTENTIAL_SOLUTIONS"
                    ].items():
                        if issue_type not in self.potential_solutions:
                            self.potential_solutions[issue_type] = []

                        # If solutions is a list, extend our list with it
                        if isinstance(solutions, list):
                            for solution in solutions:
                                if solution not in self.potential_solutions[issue_type]:
                                    self.potential_solutions[issue_type].append(
                                        solution
                                    )
                        # If it's a string, add it as a single solution
                        elif isinstance(solutions, str):
                            if solutions not in self.potential_solutions[issue_type]:
                                self.potential_solutions[issue_type].append(solutions)

                # Store sentiment data - with type checking
                if "SENTIMENT" in analysis and isinstance(analysis["SENTIMENT"], dict):
                    if not hasattr(self, "sentiment_data"):
                        self.sentiment_data = {}

                    for issue_type, sentiment in analysis["SENTIMENT"].items():
                        if issue_type not in self.sentiment_data:
                            self.sentiment_data[issue_type] = []
                        self.sentiment_data[issue_type].append(sentiment)

                # Check for sufficient depth with fallback
                sufficient_depth = "no"
                if "SUFFICIENT_DEPTH" in analysis:
                    sufficient_depth = (
                        analysis["SUFFICIENT_DEPTH"].lower()
                        if isinstance(analysis["SUFFICIENT_DEPTH"], str)
                        else "no"
                    )

                # Mark the current issue as explored if sufficient depth achieved
                current_issue = (
                    self.current_issues[self.current_issue_index]
                    if self.current_issue_index < len(self.current_issues)
                    else None
                )
                if current_issue and sufficient_depth == "yes":
                    self.explored_issues[current_issue["type"]]["explored"] = True
                    self.explored_issues[current_issue["type"]]["root_causes"] = (
                        self.root_causes.get(current_issue["type"], [])
                    )

                return analysis

            except json.JSONDecodeError as e:
                print(f"Warning: JSON parsing error in analyze_response: {e}")
                # Default analysis if JSON parsing fails
                return {
                    "ROOT_CAUSES": {},
                    "THEMES": [],
                    "POTENTIAL_SOLUTIONS": {},
                    "SUFFICIENT_DEPTH": "no",
                    "SENTIMENT": {},
                }

        except Exception as e:
            print(f"Warning: Error analyzing response: {e}")
            # Default analysis
            return {
                "ROOT_CAUSES": {},
                "THEMES": [],
                "POTENTIAL_SOLUTIONS": {},
                "SUFFICIENT_DEPTH": "no",
                "SENTIMENT": {},
            }

    def generate_findings_summary(self):
        """Generate a summary of findings about root causes and themes from conversation"""
        # If no root causes were identified, return empty string
        if not self.root_causes and not self.themes:
            conversation_text = "\n".join(
                [f"{msg['role']}: {msg['content']}" for msg in self.conversation]
            )
            issues_text = "\n".join(
                [
                    f"- {issue['type']}: {issue['description']}"
                    for issue in self.current_issues
                ]
            )

            summary_prompt = f"""
            Review this conversation about workplace issues:

            ISSUES:
            {issues_text}

            CONVERSATION:
            {conversation_text}

            Generate a brief, insightful summary of:
            1. Root causes for the issues mentioned
            2. Common themes across issues

            Format as a concise markdown summary with bullet points. Be specific and helpful.
            """

            try:
                response_text = generate_chat_completion(
                    messages=[{"role": "user", "content": summary_prompt}]
                )
                return response_text.strip()
            except Exception:
                return "No clear findings were identified in our conversation."

        # Process identified root causes and themes
        summary_text = "# Key Findings\n\n"

        for issue_type, causes in self.root_causes.items():
            if causes:
                issue_data = next(
                    (i for i in self.current_issues if i["type"] == issue_type), None
                )
                description = issue_data["description"] if issue_data else issue_type

                summary_text += f"## {issue_type.capitalize()}\n"
                summary_text += f"*{description}*\n\n"
                for cause in causes:
                    summary_text += f"- {cause}\n"
                summary_text += "\n"

        if self.themes:
            summary_text += "## Common Themes\n"
            for theme in self.themes:
                summary_text += f"- {theme}\n"

        return summary_text

    def generate_solution_summary(self):
        """Generate a helpful summary of potential solutions to address the identified issues"""
        # If no potential solutions were identified, generate basic recommendations
        if not self.potential_solutions and not self.root_causes:
            conversation_text = "\n".join(
                [f"{msg['role']}: {msg['content']}" for msg in self.conversation]
            )
            issues_text = "\n".join(
                [
                    f"- {issue['type']}: {issue['description']}"
                    for issue in self.current_issues
                ]
            )

            solution_prompt = f"""
            Review this conversation about workplace issues:

            ISSUES:
            {issues_text}

            CONVERSATION:
            {conversation_text}

            Generate 2-3 practical, supportive recommendations that:
            1. Address the employee's main concerns
            2. Offer actionable steps they can take
            3. Include ways the company can support them

            Format as brief, supportive bullet points. Be specific and empathetic.
            """

            try:
                response_text = generate_chat_completion(
                    messages=[{"role": "user", "content": solution_prompt}]
                )
                return response_text.strip()
            except Exception:
                return "Based on our conversation, I recommend discussing your concerns with your manager and considering time management strategies that could help reduce stress."

        # Process identified solutions and root causes
        prompt = f"""
        Create a supportive, practical summary of solutions for an employee based on their feedback:

        ROOT CAUSES:
        {json.dumps(self.root_causes, indent=2)}

        POTENTIAL SOLUTIONS:
        {json.dumps(self.potential_solutions, indent=2)}

        ISSUES:
        {[{'type': issue['type'], 'description': issue['description']} for issue in self.current_issues]}

        Generate 3-4 specific, actionable recommendations that:
        1. Address the main issues identified
        2. Include both immediate steps the employee can take
        3. Suggest ways the company/management can help
        4. Are empathetic and supportive

        Format as brief, clear bullet points. Be specific and practical (no fluff).
        """

        try:
            response_text = generate_chat_completion(
                messages=[{"role": "user", "content": prompt}]
            )
            return response_text.strip()
        except Exception:
            # Fallback to basic solution summary
            solution_text = (
                "Based on our conversation, here are some recommendations:\n\n"
            )

            for issue_type, solutions in self.potential_solutions.items():
                if solutions:
                    issue_data = next(
                        (i for i in self.current_issues if i["type"] == issue_type),
                        None,
                    )
                    if issue_data:
                        solution_text += f"• For {issue_data['description'].lower()}: {solutions[0]}\n"

            return solution_text

    def run(self, issues):
        """
        Run an interactive conversation about the identified issues

        Args:
            issues: List of issue dictionaries identified for the employee

        Returns:
            List of conversation messages
        """
        # Start conversation with greeting
        greeting = self.start_conversation(issues)
        print(f"Assistant: {greeting}")

        # Continue conversation until all issues are explored or user exits
        conversation_complete = False
        while not conversation_complete:
            # Get user input
            user_input = input("You: ")

            # Check for exit command
            if user_input.strip().lower() == "/exit":
                farewell = "Thank you for your time. Let me share some suggestions based on our conversation before you go."
                solution_summary = self.generate_solution_summary()
                combined_message = f"{farewell}\n\n{solution_summary}"

                self.conversation.append(
                    {"role": "assistant", "content": combined_message}
                )
                print(f"Assistant: {combined_message}")
                break

            # Add user input to conversation history
            self.conversation.append({"role": "user", "content": user_input})

            # Analyze the response
            analysis = self.analyze_response(user_input, self.conversation[-4:])

            # Move to next issue if current one is sufficiently explored
            if self.current_issue_index < len(self.current_issues):
                current_issue = self.current_issues[self.current_issue_index]
                sufficient_depth = (
                    analysis.get("SUFFICIENT_DEPTH", "no").lower() == "yes"
                )

                if sufficient_depth or self.follow_up_count >= self.max_follow_ups:
                    # Mark current issue as explored
                    if current_issue:
                        self.explored_issues[current_issue["type"]]["explored"] = True

                    # Move to next issue
                    self.current_issue_index += 1
                    self.follow_up_count = 0
                else:
                    # Continue with follow-up questions on current issue
                    self.follow_up_count += 1

            # Check if all issues have been explored
            all_explored = all(
                data["explored"] for data in self.explored_issues.values()
            )

            # Generate next question or wrap up
            if all_explored or self.current_issue_index >= len(self.current_issues):
                # Generate a summary of findings
                self.generate_findings_summary()

                # Generate solutions based on the conversation (NEW)
                solutions = self.generate_solution_summary()

                # Create a helpful closing message with solutions
                closing_message = f"""Thank you for sharing your thoughts and experiences. Based on our conversation, I have some suggestions that might help:

{solutions}

I hope these recommendations are helpful. Your feedback is valuable and will help us create better workplace solutions."""

                self.conversation.append(
                    {"role": "assistant", "content": closing_message}
                )
                print(f"Assistant: {closing_message}")

                conversation_complete = True
            else:
                # Generate next question based on updated conversation history
                next_question = self.generate_question(self.conversation[-6:])

                # Add to conversation
                self.conversation.append(
                    {"role": "assistant", "content": next_question}
                )
                print(f"Assistant: {next_question}")

        return self.conversation


# 3. Report Generator Agent
class ReportGeneratorAgent:
    def __init__(self):
        pass

    def generate_report(self, employee_id, knowledge_graph, issues, conversation):
        """Generate a structured employee report based on knowledge graph and conversation"""
        # Convert the knowledge graph to a dictionary format for easier analysis
        graph_data = self.graph_to_dict(knowledge_graph)

        # Extract key metrics from the graph
        metrics = self.extract_metrics(graph_data, employee_id)

        # Process conversation to extract key insights
        # Convert conversation to plain text format for analysis
        conversation_text = ""
        for msg in conversation:
            if msg["role"] == "user":
                conversation_text += f"Employee: {msg['content']}\n"
            else:
                conversation_text += f"HR Bot: {msg['content']}\n"

        # Prepare structured report prompt
        prompt = f"""
        Generate a professional HR report for employee {employee_id} based on the following data.

        KEY METRICS:
        {json.dumps(metrics, indent=2)}

        IDENTIFIED ISSUES:
        {json.dumps(issues, indent=2)}

        CONVERSATION INSIGHTS:
        {conversation_text[:2000]}

        FORMAT THE REPORT WITH THESE SECTIONS:
        1. Executive Summary (3-4 sentences overview)
        2. Key Metrics Analysis (bullet points of important metrics)
        3. Primary Issues Identified (bullet points)
        4. Root Causes (based on conversation)
        5. Recommended Actions (3-5 specific recommendations)

        The report should be factual, professional, and action-oriented. No fluff or filler content.
        """

        try:
            response_text = generate_chat_completion(
                messages=[{"role": "user", "content": prompt}]
            )
            return response_text
        except Exception as e:
            print(f"Error generating report content: {e}")
            return f"Error generating report for employee {employee_id}: {str(e)}"

    def get_hr_intervention(self, report, conversation):
        """Generate HR intervention recommendations based on the report and raw conversation"""
        
        conversation_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in conversation]) if conversation else "No conversation data"
        
        prompt = f"""
        Based on the following employee report and the raw conversation transcript, analyze whether formal HR intervention is needed:

        REPORT:
        {report}
        
        RAW CONVERSATION:
        {conversation_text}

        Carefully analyze BOTH the report and the raw conversation for indicators of:
        1. Work-related trauma
        2. Clinical depression signs
        3. Severe burnout or exhaustion
        4. Extreme dissatisfaction with work environment
        5. Severe anxiety or panic attacks
        6. Explicit statements indicating a high risk to well-being or retention

        Return a JSON object with:
        1. "risk_level": One of ["none", "low", "medium", "high", "critical"]
        2. "indicators": List of specific concerning phrases or patterns detected
        3. "urgent_action_required": Boolean (Set to True if risk_level is "high" or "critical", OR if severe burnout/trauma is detected)
        4. "recommendations": List of appropriate mental health support recommendations

        If no concerning signs are present, indicate a "none" or "low" risk level.
        """

        try:
            response_text = generate_chat_completion(
                messages=[{"role": "user", "content": prompt}],
                response_format_json=True
            )
            response_text = response_text.strip()

            # Convert JSON string to Python object
            try:
                # Remove any formatting or markdown code blocks that might be present
                clean_json = (
                    response_text.replace("```json", "").replace("```", "").strip()
                )
                result = json.loads(clean_json)
                return result
            except json.JSONDecodeError as e:
                print(f"Error parsing JSON response: {e}")
                return {
                    "hr_intervention_needed": False,
                    "reason": "Error parsing recommendation data.",
                }
        except Exception as e:
            print(f"Error generating HR intervention assessment: {e}")
            return {
                "hr_intervention_needed": False,
                "reason": "Error generating HR intervention assessment.",
            }

    def graph_to_dict(self, G):
        result = {}
        for node in G.nodes:
            result[node] = dict(G.nodes[node])
        return result

    def extract_metrics(self, graph_data, employee_id):
        metrics = {}

        # Extract vibe metrics
        vibe_node = graph_data.get(f"{employee_id}_vibe", {})
        if vibe_node:
            vibe_scores = vibe_node.get("scores", [])
            metrics["average_vibe"] = (
                sum(vibe_scores) / len(vibe_scores) if vibe_scores else 0
            )
            metrics["vibe_trend"] = vibe_node.get("trend", "unknown")

        # Extract activity metrics
        activity_node = graph_data.get(f"{employee_id}_activity", {})
        if activity_node:
            metrics["avg_work_hours"] = activity_node.get("avg_work_hours", 0)
            metrics["avg_meetings"] = activity_node.get("avg_meetings", 0)
            metrics["avg_messages"] = activity_node.get("avg_messages", 0)
            metrics["avg_emails"] = activity_node.get("avg_emails", 0)

        # Extract performance metrics
        performance_node = graph_data.get(f"{employee_id}_performance", {})
        if performance_node:
            metrics["performance_rating"] = performance_node.get("rating", 0)
            metrics["promotion_consideration"] = performance_node.get(
                "promotion", "unknown"
            )

        # Extract leave metrics
        leave_node = graph_data.get(f"{employee_id}_leave", {})
        if leave_node:
            metrics["leave_count"] = leave_node.get("leave_count", 0)
            metrics["leave_days_total"] = leave_node.get("leave_days_total", 0)
            metrics["leave_types"] = leave_node.get("leave_types", {})

        # Extract rewards metrics
        rewards_node = graph_data.get(f"{employee_id}_rewards", {})
        if rewards_node:
            metrics["reward_count"] = rewards_node.get("reward_count", 0)
            metrics["rewards_points"] = rewards_node.get("rewards_points", 0)

        return metrics

    def run(self, employee_id, knowledge_graph, issues, conversation_history):
        # Generate the report
        report = self.generate_report(
            employee_id, knowledge_graph, issues, conversation_history
        )

        # Save the report to a file
        report_filename = f"emp_{employee_id}_report.txt"
        with open(report_filename, "w") as f:
            f.write(report)

        print(f"Report saved to {report_filename}")

        return report



# removed: build_workflow() and run_hr_analysis() — these used the old DataFrame-based
# GraphBuilderAgent. The chatbot now uses per-request DB-backed instances created in chat.py — by aaryan

# removed: module-level load_datasets() call and graph_builder singleton
# The chatbot no longer loads CSVs at import time — by aaryan


# Example usage (standalone testing) — updated to use DB session — by aaryan
def main():
    from app.utils.db import SessionLocal

    try:
        db = SessionLocal()
        employee_id = "EMP0387"

        graph_builder = GraphBuilderAgent(db)
        chatbot = ChatbotAgent()
        report_generator = ReportGeneratorAgent()

        # Build knowledge graph and identify issues
        knowledge_graph, issues = graph_builder.run(employee_id)

        print(f"Found {len(issues)} potential issues for Employee {employee_id}")
        print("Starting interactive conversation...\n")

        # Run interactive conversation
        conversation = chatbot.run(issues)

        print("\nConversation complete! Generating report...")

        # Generate and save report
        report_generator.run(employee_id, knowledge_graph, issues, conversation)

        print(f"Successfully generated report for employee {employee_id}")

    except Exception as e:
        print(f"Error generating report: {e}")
        import traceback

        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    main()

