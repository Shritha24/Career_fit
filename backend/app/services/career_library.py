"""
Career Library & Role Catalog Service
Contains 260+ structured, modern industry career roles with skill taxonomies,
psychometric trait mappings, and deterministic alignment calculation engine.
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.app.models.models import CareerRole

CAREER_ROLES_CATALOG: List[Dict[str, Any]] = [
    # =========================================================================
    # DOMAIN 1: SOFTWARE ENGINEERING & APPLICATION DEVELOPMENT (35+ Roles)
    # =========================================================================
    {
        "role_code": "SWE_001",
        "title": "Software Development Engineer (SDE-1)",
        "domain": "Software Engineering",
        "description": "Designs, writes, and tests robust, scalable backend and full-stack software components following core object-oriented principles and data structure patterns.",
        "required_skills": ["Data Structures", "Algorithms", "Java/Python/C++", "OOP Concepts", "Git", "REST APIs"],
        "preferred_skills": ["Microservices", "Docker", "SQL", "Unit Testing", "CI/CD"],
        "technical_skills": ["Java", "Python", "C++", "Data Structures", "Algorithms", "DBMS"],
        "soft_skills": ["Problem Solving", "Collaboration", "Attention to Detail", "Learning Agility"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Problem Solving", "Learning Orientation", "Teamwork"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["Backend Developer", "Full Stack Developer", "Systems Engineer"]
    },
    {
        "role_code": "SWE_002",
        "title": "Backend Developer (Python / Django / FastAPI)",
        "domain": "Software Engineering",
        "description": "Constructs performant server-side APIs, database query pipelines, and asynchronous business logic using Python frameworks.",
        "required_skills": ["Python", "FastAPI", "Django", "PostgreSQL", "REST APIs", "Git"],
        "preferred_skills": ["Redis", "Celery", "Docker", "SQLAlchemy", "PyTest"],
        "technical_skills": ["Python", "SQL", "RESTful Architecture", "ORM", "Linux"],
        "soft_skills": ["Analytical Mindset", "Logical Reasoning", "Self-Management"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Problem Solving", "Focus"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA",
        "is_entry_level": True,
        "related_roles": ["SDE-1", "API Engineer", "Full Stack Developer"]
    },
    {
        "role_code": "SWE_003",
        "title": "Backend Developer (Java / Spring Boot)",
        "domain": "Software Engineering",
        "description": "Engineers enterprise-grade distributed services, RESTful microservices, and high-throughput transactional backends using Java and Spring ecosystem.",
        "required_skills": ["Java", "Spring Boot", "Hibernate / JPA", "SQL / RDBMS", "OOP", "Git"],
        "preferred_skills": ["Kafka", "Docker", "Kubernetes", "Microservices", "Maven / Gradle"],
        "technical_skills": ["Core Java", "Spring Framework", "MySQL / Oracle", "REST APIs"],
        "soft_skills": ["Code Quality", "Collaboration", "Systematic Thinking"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Workplace Discipline", "Teamwork"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE or MCA",
        "is_entry_level": True,
        "related_roles": ["Java Enterprise Engineer", "Microservices Developer", "SDE-1"]
    },
    {
        "role_code": "SWE_004",
        "title": "Backend Developer (Node.js / Express)",
        "domain": "Software Engineering",
        "description": "Develops asynchronous, event-driven web services, real-time WebSocket applications, and API gateways using JavaScript/TypeScript.",
        "required_skills": ["JavaScript", "TypeScript", "Node.js", "Express.js", "MongoDB / PostgreSQL", "REST APIs"],
        "preferred_skills": ["GraphQL", "Redis", "JWT Auth", "Docker", "Socket.io"],
        "technical_skills": ["Node.js", "TypeScript", "NoSQL", "SQL", "Asynchronous Programming"],
        "soft_skills": ["Agility", "Communication", "Problem Solving"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Creativity", "Problem Solving", "Adaptability"],
        "education_relevance": "B.E./B.Tech in CSE/IT or BCA/MCA",
        "is_entry_level": True,
        "related_roles": ["Full Stack Developer (MERN)", "API Developer", "Serverless Engineer"]
    },
    {
        "role_code": "SWE_005",
        "title": "Frontend Engineer (React / TypeScript)",
        "domain": "Software Engineering",
        "description": "Crafts responsive, accessible, high-performance single page applications (SPAs) and interactive client interfaces using React and modern CSS.",
        "required_skills": ["HTML5", "CSS3 / Tailwind", "JavaScript (ES6+)", "TypeScript", "React.js", "Redux / Zustand"],
        "preferred_skills": ["Next.js", "Responsive Web Design", "Web Performance", "Jest / React Testing Library"],
        "technical_skills": ["React", "TypeScript", "CSS Layouts", "DOM Manipulation", "REST API Integration"],
        "soft_skills": ["User Empathy", "Design Sensibility", "Communication"],
        "aptitude_relevance": "Medium",
        "communication_relevance": "High",
        "psychometric_traits": ["Creativity", "Attention to Detail", "Teamwork"],
        "education_relevance": "B.E./B.Tech in CSE/IT or BCA/MCA/B.Sc",
        "is_entry_level": True,
        "related_roles": ["UI Developer", "Full Stack Developer", "Web Application Developer"]
    },
    {
        "role_code": "SWE_006",
        "title": "Frontend Engineer (Angular)",
        "domain": "Software Engineering",
        "description": "Builds robust enterprise client applications with strict type safety, dependency injection, RxJS streams, and component modularity.",
        "required_skills": ["TypeScript", "Angular", "RxJS", "HTML5 / SCSS", "REST Integration", "Git"],
        "preferred_skills": ["NgRx", "Angular Material", "Unit Testing (Jasmine/Karma)", "PWA"],
        "technical_skills": ["Angular", "TypeScript", "RxJS", "State Management", "Component Architecture"],
        "soft_skills": ["Structured Thinking", "Collaboration", "Patience"],
        "aptitude_relevance": "Medium",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Workplace Discipline", "Teamwork"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA",
        "is_entry_level": True,
        "related_roles": ["Frontend Engineer", "Enterprise Web Developer"]
    },
    {
        "role_code": "SWE_007",
        "title": "Frontend Engineer (Vue.js / Nuxt)",
        "domain": "Software Engineering",
        "description": "Develops reactive, modular web applications utilizing the Vue Composition API, Pinia state management, and Nuxt server-side rendering.",
        "required_skills": ["JavaScript (ES6+)", "Vue.js", "Pinia / Vuex", "HTML5 / CSS3", "REST APIs"],
        "preferred_skills": ["Nuxt.js", "TypeScript", "Tailwind CSS", "Vite"],
        "technical_skills": ["Vue.js", "JavaScript", "Responsive Design", "Component Design"],
        "soft_skills": ["Adaptability", "Creativity", "Team Player"],
        "aptitude_relevance": "Medium",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Creativity", "Learning Orientation", "Communication"],
        "education_relevance": "B.E./B.Tech in CSE/IT or BCA/MCA",
        "is_entry_level": True,
        "related_roles": ["Frontend Developer", "Web Developer"]
    },
    {
        "role_code": "SWE_008",
        "title": "Full Stack Developer (MERN Stack)",
        "domain": "Software Engineering",
        "description": "Builds end-to-end web applications managing everything from React interfaces to Node/Express backends and MongoDB data schemas.",
        "required_skills": ["MongoDB", "Express.js", "React.js", "Node.js", "JavaScript", "REST APIs", "Git"],
        "preferred_skills": ["TypeScript", "JWT / OAuth", "Docker", "AWS / Vercel Deployment", "Tailwind CSS"],
        "technical_skills": ["Full Stack JS", "NoSQL Modeling", "State Management", "API Design"],
        "soft_skills": ["Versatility", "Problem Solving", "Time Management"],
        "aptitude_relevance": "High",
        "communication_relevance": "High",
        "psychometric_traits": ["Adaptability", "Problem Solving", "Initiative"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["Full Stack Developer", "Web App Developer", "Product Engineer"]
    },
    {
        "role_code": "SWE_009",
        "title": "Full Stack Developer (Java + React)",
        "domain": "Software Engineering",
        "description": "Constructs enterprise web applications pairing Spring Boot microservices backends with reactive React/TypeScript frontend architectures.",
        "required_skills": ["Java", "Spring Boot", "React.js", "SQL / PostgreSQL", "REST APIs", "Git"],
        "preferred_skills": ["TypeScript", "Hibernate", "Docker", "Tailwind CSS", "CI/CD"],
        "technical_skills": ["Java", "React", "Spring Boot", "Relational Databases", "Full Stack Integration"],
        "soft_skills": ["Multi-tasking", "Structured Communication", "Teamwork"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Work Style", "Teamwork"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE or MCA",
        "is_entry_level": True,
        "related_roles": ["Enterprise Full Stack Engineer", "Java Developer", "SDE-1"]
    },
    {
        "role_code": "SWE_010",
        "title": "Full Stack Developer (Python + React / Django)",
        "domain": "Software Engineering",
        "description": "Implements data-intensive web portals combining Django / FastAPI backends with rich React dashboards and reporting modules.",
        "required_skills": ["Python", "Django / FastAPI", "React.js", "PostgreSQL", "REST APIs", "Git"],
        "preferred_skills": ["Celery", "Redis", "TypeScript", "Docker", "Chart.js / D3"],
        "technical_skills": ["Python", "React", "Database Querying", "API Architecture"],
        "soft_skills": ["Analytical Thinking", "Creativity", "Self-Starter"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Problem Solving", "Learning Orientation", "Analytical Thinking"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE or MCA",
        "is_entry_level": True,
        "related_roles": ["Full Stack Engineer", "Python Developer", "SDE-1"]
    },
    {
        "role_code": "SWE_011",
        "title": "Android Application Developer (Kotlin)",
        "domain": "Software Engineering",
        "description": "Builds native Android applications using Kotlin, Jetpack Compose, MVVM architecture, and Android SDK components.",
        "required_skills": ["Kotlin", "Android SDK", "Jetpack Compose", "Coroutines / Flow", "Room DB", "REST APIs / Retrofit"],
        "preferred_skills": ["Dagger-Hilt", "Material Design 3", "Firebase", "Git", "Play Store Deployment"],
        "technical_skills": ["Kotlin", "Android Studio", "Mobile Architecture", "JSON Parsing"],
        "soft_skills": ["User Centricity", "Debugging Focus", "Creativity"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Attention to Detail", "Problem Solving", "Learning Orientation"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["Mobile Developer", "iOS Developer", "Cross-Platform Mobile Engineer"]
    },
    {
        "role_code": "SWE_012",
        "title": "iOS Application Developer (Swift / SwiftUI)",
        "domain": "Software Engineering",
        "description": "Develops native Apple iOS applications with Swift, SwiftUI, Combine framework, CoreData, and Apple Human Interface Guidelines.",
        "required_skills": ["Swift", "SwiftUI", "UIKit", "Xcode", "REST APIs / URLSession", "Git"],
        "preferred_skills": ["Combine", "CoreData / SwiftData", "CocoaPods / SPM", "App Store Submission"],
        "technical_skills": ["Swift", "iOS Frameworks", "Mobile UI/UX", "Asynchronous Networking"],
        "soft_skills": ["Design Aesthetics", "Precision", "Problem Solving"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Attention to Detail", "Creativity", "Analytical Thinking"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["Mobile App Developer", "macOS Developer", "Apple Platform Engineer"]
    },
    {
        "role_code": "SWE_013",
        "title": "Cross-Platform Mobile Developer (Flutter / Dart)",
        "domain": "Software Engineering",
        "description": "Constructs high-performance multi-platform mobile applications for iOS and Android from a single Dart codebase with state management.",
        "required_skills": ["Dart", "Flutter SDK", "Bloc / Provider / Riverpod", "REST API Integration", "Git"],
        "preferred_skills": ["Firebase", "Hive / SQLite", "Custom Animations", "Platform Channels"],
        "technical_skills": ["Dart", "Flutter Widget Tree", "State Management", "Mobile Architecture"],
        "soft_skills": ["Rapid Prototyping", "Flexibility", "User Experience Focus"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Creativity", "Adaptability", "Problem Solving"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["Mobile Developer", "React Native Developer", "App Engineer"]
    },
    {
        "role_code": "SWE_014",
        "title": "Cross-Platform Mobile Developer (React Native)",
        "domain": "Software Engineering",
        "description": "Builds native-feel cross-platform mobile apps for iOS and Android using React Native, TypeScript, and native bridge modules.",
        "required_skills": ["JavaScript", "TypeScript", "React Native", "Redux", "REST APIs", "Git"],
        "preferred_skills": ["Expo", "Native Modules (Java/Obj-C)", "AsyncStorage", "Push Notifications"],
        "technical_skills": ["React Native", "Mobile Navigation", "Performance Tuning", "Component Design"],
        "soft_skills": ["Versatility", "Collaboration", "Attention to Detail"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Adaptability", "Teamwork", "Problem Solving"],
        "education_relevance": "B.E./B.Tech in CSE/IT or BCA/MCA",
        "is_entry_level": True,
        "related_roles": ["Flutter Developer", "Frontend Developer", "Mobile Engineer"]
    },
    {
        "role_code": "SWE_015",
        "title": "Systems Software Engineer (C / C++)",
        "domain": "Software Engineering",
        "description": "Writes low-level, high-performance system utilities, memory-efficient operating system modules, compilers, and networking daemons.",
        "required_skills": ["C", "C++ (11/14/17)", "Data Structures", "Pointers & Memory Management", "Linux OS Internals", "POSIX APIs"],
        "preferred_skills": ["Multi-threading", "Valgrind / GDB", "Socket Programming", "CMake", "Assembly"],
        "technical_skills": ["C++", "Memory Optimization", "Operating Systems", "Computer Architecture"],
        "soft_skills": ["Deep Focus", "Analytical Rigor", "Patience"],
        "aptitude_relevance": "High",
        "communication_relevance": "Low",
        "psychometric_traits": ["Analytical Thinking", "Problem Solving", "Stress Resilience"],
        "education_relevance": "B.E./B.Tech in CSE/ECE/EE",
        "is_entry_level": True,
        "related_roles": ["Embedded Software Engineer", "Kernel Developer", "Firmware Engineer"]
    },
    {
        "role_code": "SWE_016",
        "title": "C# / .NET Core Developer",
        "domain": "Software Engineering",
        "description": "Engineers scalable enterprise backends, ASP.NET Core APIs, and microservices on Microsoft Azure and Windows/Linux server stacks.",
        "required_skills": ["C#", ".NET Core / .NET 8", "ASP.NET Web API", "Entity Framework", "SQL Server", "Git"],
        "preferred_skills": ["LINQ", "Azure Cloud", "Docker", "xUnit", "Microservices"],
        "technical_skills": ["C#", ".NET Core", "SQL Server", "RESTful APIs", "OOP Patterns"],
        "soft_skills": ["Systematic Mindset", "Reliability", "Team Collaboration"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Work Style", "Analytical Thinking", "Teamwork"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA",
        "is_entry_level": True,
        "related_roles": ["Enterprise .NET Developer", "Backend Developer", "SDE-1"]
    },
    {
        "role_code": "SWE_017",
        "title": "Golang Backend Engineer",
        "domain": "Software Engineering",
        "description": "Develops highly concurrent microservices, distributed streaming backends, and low-latency networking services using Go.",
        "required_skills": ["Go (Golang)", "Goroutines & Channels", "REST / gRPC", "SQL / NoSQL", "Git", "Docker"],
        "preferred_skills": ["Kubernetes", "Kafka", "Microservices", "Prometheus", "Redis"],
        "technical_skills": ["Go", "Concurrency Patterns", "Distributed Systems", "API Gateways"],
        "soft_skills": ["Clarity of Thought", "Efficiency Focus", "Problem Solving"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Learning Orientation", "Adaptability"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA",
        "is_entry_level": True,
        "related_roles": ["Cloud Software Engineer", "Backend Developer", "Distributed Systems Engineer"]
    },
    {
        "role_code": "SWE_018",
        "title": "Rust Systems Developer",
        "domain": "Software Engineering",
        "description": "Builds memory-safe, zero-cost abstraction systems software, cryptography modules, game engines, and WebAssembly packages in Rust.",
        "required_skills": ["Rust", "Ownership & Borrowing", "Async Rust (Tokio)", "Memory Safety", "Cargo", "Git"],
        "preferred_skills": ["WebAssembly (Wasm)", "C FFI", "Concurrency", "Linux Kernel"],
        "technical_skills": ["Rust", "System Architecture", "Performance Profiling", "Data Structures"],
        "soft_skills": ["Perseverance", "Analytical Rigor", "Continuous Learning"],
        "aptitude_relevance": "High",
        "communication_relevance": "Low",
        "psychometric_traits": ["Analytical Thinking", "Problem Solving", "Learning Orientation"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE",
        "is_entry_level": True,
        "related_roles": ["Systems Engineer", "Security Engineer", "WebAssembly Specialist"]
    },
    {
        "role_code": "SWE_019",
        "title": "API & Integration Engineer",
        "domain": "Software Engineering",
        "description": "Specializes in designing, documenting, securing, and integrating RESTful, GraphQL, and Webhook APIs across disparate enterprise applications.",
        "required_skills": ["REST APIs", "JSON / XML", "Postman", "OpenAPI / Swagger", "Authentication (OAuth/JWT)", "Python/Node.js"],
        "preferred_skills": ["Kong / Apigee Gateway", "GraphQL", "Webhook Systems", "SQL"],
        "technical_skills": ["API Design", "Network Protocols", "Security Tokens", "Data Transformations"],
        "soft_skills": ["Cross-team Communication", "Documentation Skills", "Patience"],
        "aptitude_relevance": "Medium",
        "communication_relevance": "High",
        "psychometric_traits": ["Communication", "Teamwork", "Attention to Detail"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["Backend Developer", "Solutions Architect", "Integration Specialist"]
    },
    {
        "role_code": "SWE_020",
        "title": "GraphQL / Schema Architect",
        "domain": "Software Engineering",
        "description": "Implements federated GraphQL schemas, Apollo Server resolvers, and efficient client query pipelines minimizing over-fetching.",
        "required_skills": ["GraphQL", "TypeScript / Node.js", "Schema Definition Language (SDL)", "REST Federation", "Git"],
        "preferred_skills": ["Apollo Federation", "Prisma / TypeORM", "DataLoader / N+1 Optimization", "PostgreSQL"],
        "technical_skills": ["GraphQL", "TypeScript", "Database Optimization", "API Gateways"],
        "soft_skills": ["Abstraction Capability", "Team Collaboration", "Problem Solving"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Creativity", "Teamwork"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA",
        "is_entry_level": True,
        "related_roles": ["Backend Developer", "API Engineer", "Full Stack Developer"]
    },

    # =========================================================================
    # DOMAIN 2: DATA SCIENCE, ANALYTICS & BIG DATA (30+ Roles)
    # =========================================================================
    {
        "role_code": "DATA_001",
        "title": "Junior Data Analyst",
        "domain": "Data Science & Analytics",
        "description": "Analyzes raw transactional data, extracts key performance indicators (KPIs), crafts interactive dashboards, and communicates actionable business insights.",
        "required_skills": ["SQL", "Excel / Spreadsheets", "Python / Pandas", "Power BI / Tableau", "Descriptive Statistics"],
        "preferred_skills": ["Data Cleaning", "Storytelling with Data", "NumPy / Matplotlib", "Business Metrics"],
        "technical_skills": ["Advanced SQL (Joins, Window Functions)", "Python", "BI Dashboards", "Data Modeling"],
        "soft_skills": ["Data Storytelling", "Curiosity", "Business Communication", "Analytical Rigor"],
        "aptitude_relevance": "High",
        "communication_relevance": "High",
        "psychometric_traits": ["Analytical Thinking", "Problem Solving", "Communication", "Attention to Detail"],
        "education_relevance": "B.E./B.Tech (All Branches), MCA, BCA, B.Sc (Stats/Math/CS)",
        "is_entry_level": True,
        "related_roles": ["Business Intelligence Analyst", "Product Analyst", "Data Engineer"]
    },
    {
        "role_code": "DATA_002",
        "title": "Business Intelligence (BI) Analyst",
        "domain": "Data Science & Analytics",
        "description": "Designs enterprise Power BI and Tableau dashboards, builds dimensional Star/Snowflake schemas, and tracks executive metrics.",
        "required_skills": ["Power BI (DAX, Power Query)", "SQL", "Tableau", "Data Warehousing Basics", "Excel"],
        "preferred_skills": ["SSIS / ETL", "Snowflake / BigQuery", "Financial Metrics", "Storytelling"],
        "technical_skills": ["DAX", "Data Modeling", "SQL Query Optimization", "Data Visualization"],
        "soft_skills": ["Executive Presentation", "Stakeholder Management", "Structured Thinking"],
        "aptitude_relevance": "High",
        "communication_relevance": "High",
        "psychometric_traits": ["Communication", "Analytical Thinking", "Workplace Discipline"],
        "education_relevance": "B.E./B.Tech, BBA (Analytics), MCA, BCA",
        "is_entry_level": True,
        "related_roles": ["Data Analyst", "Tableau Developer", "Data Visualization Specialist"]
    },
    {
        "role_code": "DATA_003",
        "title": "Associate Data Scientist",
        "domain": "Data Science & Analytics",
        "description": "Develops predictive machine learning models, performs statistical hypothesis testing, and extracts patterns from high-dimensional datasets.",
        "required_skills": ["Python (Scikit-Learn, Pandas, NumPy)", "SQL", "Probability & Statistics", "Supervised/Unsupervised ML", "Data Preprocessing"],
        "preferred_skills": ["Jupyter", "Feature Engineering", "A/B Testing", "Seaborn / Plotly", "Linear Algebra"],
        "technical_skills": ["Python", "Machine Learning Algorithms", "Statistical Testing", "SQL", "Data Wrangling"],
        "soft_skills": ["Scientific Curiosity", "Critical Thinking", "Communication"],
        "aptitude_relevance": "High",
        "communication_relevance": "High",
        "psychometric_traits": ["Analytical Thinking", "Problem Solving", "Learning Orientation", "Creativity"],
        "education_relevance": "B.E./B.Tech in CSE/Data Science/AI/Stats or M.Sc/MCA",
        "is_entry_level": True,
        "related_roles": ["Machine Learning Engineer", "Data Analyst", "Quantitative Analyst"]
    },
    {
        "role_code": "DATA_004",
        "title": "Junior Data Engineer",
        "domain": "Data Science & Analytics",
        "description": "Builds and maintains automated data ingestion pipelines (ETL/ELT), database staging layers, and schema migrations.",
        "required_skills": ["Python", "Advanced SQL", "Relational Databases (PostgreSQL/MySQL)", "Linux", "Git"],
        "preferred_skills": ["Apache Spark / PySpark", "Airflow", "Docker", "AWS S3 / GCP GCS", "Data Warehousing"],
        "technical_skills": ["SQL", "Python", "ETL Architecture", "Database Partitioning", "Data Warehousing"],
        "soft_skills": ["Systematic Execution", "Problem Solving", "Collaboration"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Work Style", "Stress Resilience"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE or MCA",
        "is_entry_level": True,
        "related_roles": ["Big Data Engineer", "Database Administrator", "Analytics Engineer"]
    },
    {
        "role_code": "DATA_005",
        "title": "Analytics Engineer (dbt / Snowflake / BigQuery)",
        "domain": "Data Science & Analytics",
        "description": "Transforms raw staging data into clean, documented, tested dimensional data models for analytics consumption using dbt and modern cloud warehouses.",
        "required_skills": ["SQL (Advanced CTEs, Windowing)", "dbt (Data Build Tool)", "Data Warehousing", "Git", "Python"],
        "preferred_skills": ["Snowflake", "Google BigQuery", "Looker", "CI/CD for Data"],
        "technical_skills": ["dbt", "Cloud Data Warehouses", "Data Modeling (Kimball)", "Version Control"],
        "soft_skills": ["Data Governance Mindset", "Communication", "Accuracy"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Attention to Detail", "Analytical Thinking", "Teamwork"],
        "education_relevance": "B.E./B.Tech in CSE/IT or BCA/MCA",
        "is_entry_level": True,
        "related_roles": ["Data Analyst", "Data Engineer", "BI Developer"]
    },
    {
        "role_code": "DATA_006",
        "title": "Product Analyst",
        "domain": "Data Science & Analytics",
        "description": "Tracks user engagement funnels, retention cohorts, feature adoption, and designs A/B experiments to steer digital product roadmaps.",
        "required_skills": ["SQL", "Product Analytics (Mixpanel/Amplitude)", "A/B Testing Methodology", "Python / Excel", "Cohort Analysis"],
        "preferred_skills": ["Statistics", "Data Visualization", "User Journey Mapping", "Figma Basics"],
        "technical_skills": ["SQL", "Funnel Analysis", "Statistical Significance", "Dashboarding"],
        "soft_skills": ["Product Sense", "Cross-functional Communication", "Empathy"],
        "aptitude_relevance": "High",
        "communication_relevance": "High",
        "psychometric_traits": ["Analytical Thinking", "Communication", "Decision Making", "Creativity"],
        "education_relevance": "B.E./B.Tech (Any Branch), BBA/MBA, MCA",
        "is_entry_level": True,
        "related_roles": ["Data Analyst", "Product Manager", "Growth Analyst"]
    },
    {
        "role_code": "DATA_007",
        "title": "Big Data Engineer (Hadoop / Spark / Kafka)",
        "domain": "Data Science & Analytics",
        "description": "Builds high-throughput real-time and batch distributed computation pipelines processing terabytes of unstructured event logs.",
        "required_skills": ["Scala / Java / Python", "Apache Spark (PySpark)", "SQL", "Distributed Computing", "Linux"],
        "preferred_skills": ["Apache Kafka", "Hadoop HDFS", "Hive", "Cassandra", "AWS EMR"],
        "technical_skills": ["PySpark", "Kafka Streams", "NoSQL Data Modeling", "Cluster Management"],
        "soft_skills": ["Perseverance", "System Architecture Thinking", "Patience"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Problem Solving", "Stress Resilience"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE",
        "is_entry_level": True,
        "related_roles": ["Data Engineer", "Cloud Data Architect", "Platform Engineer"]
    },
    {
        "role_code": "DATA_008",
        "title": "Quantitative Analyst (Junior Quant)",
        "domain": "Data Science & Analytics",
        "description": "Applies mathematical modeling, stochastic calculus, time series forecasting, and algorithmic simulation to financial and trading datasets.",
        "required_skills": ["Python / R", "Time Series Analysis (ARIMA, GARCH)", "Linear Algebra & Calculus", "SQL", "Statistics & Probability"],
        "preferred_skills": ["Pandas", "C++", "Financial Derivatives Basics", "Monte Carlo Simulations"],
        "technical_skills": ["Quantitative Modeling", "Python", "Mathematical Formulations", "Time Series Modeling"],
        "soft_skills": ["Intellectual Rigor", "Fast Reaction Time", "Analytical Precision"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Problem Solving", "Decision Making", "Stress Resilience"],
        "education_relevance": "B.E./B.Tech (CSE/ECE/Math/EE), M.Sc (Stats/Math/Physics), Economics",
        "is_entry_level": True,
        "related_roles": ["Risk Analyst", "Data Scientist", "Financial Modeler"]
    },

    # =========================================================================
    # DOMAIN 3: ARTIFICIAL INTELLIGENCE & MACHINE LEARNING (25+ Roles)
    # =========================================================================
    {
        "role_code": "AI_001",
        "title": "Machine Learning Engineer (MLOps)",
        "domain": "Artificial Intelligence & ML",
        "description": "Deploys, monitors, containerizes, and scales trained machine learning models into production inference microservices.",
        "required_skills": ["Python", "Scikit-Learn / PyTorch", "Docker", "FastAPI", "Git", "ML Model Evaluation"],
        "preferred_skills": ["MLflow", "Kubernetes", "AWS SageMaker", "ONNX", "CI/CD Pipelines"],
        "technical_skills": ["Python", "Model Deployment", "Docker Containerization", "API Integration", "MLOps"],
        "soft_skills": ["Engineering Discipline", "Problem Solving", "Continuous Learning"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Learning Orientation", "Problem Solving"],
        "education_relevance": "B.E./B.Tech in CSE/AI/Data Science or M.Tech/MCA",
        "is_entry_level": True,
        "related_roles": ["Data Scientist", "AI Engineer", "Backend Developer"]
    },
    {
        "role_code": "AI_002",
        "title": "Generative AI & LLM Application Developer",
        "domain": "Artificial Intelligence & ML",
        "description": "Constructs generative AI applications, Retrieval-Augmented Generation (RAG) pipelines, vector database search, and prompt chaining agents.",
        "required_skills": ["Python", "LangChain / LlamaIndex", "LLM APIs (Gemini / OpenAI / Anthropic)", "Vector Databases (Chroma/Pinecone)", "REST APIs"],
        "preferred_skills": ["Prompt Engineering", "FastAPI", "Embedding Models", "Docker", "Next.js Integration"],
        "technical_skills": ["RAG Architecture", "Vector Search", "Python", "LLM Fine-Tuning Basics", "API Chaining"],
        "soft_skills": ["Creativity", "Experimental Mindset", "Clear Communication"],
        "aptitude_relevance": "High",
        "communication_relevance": "High",
        "psychometric_traits": ["Creativity", "Learning Orientation", "Problem Solving", "Adaptability"],
        "education_relevance": "B.E./B.Tech in CSE/IT/AI or MCA",
        "is_entry_level": True,
        "related_roles": ["AI Solutions Engineer", "Full Stack AI Developer", "NLP Engineer"]
    },
    {
        "role_code": "AI_003",
        "title": "Computer Vision Engineer",
        "domain": "Artificial Intelligence & ML",
        "description": "Develops visual perception systems for object detection, image segmentation, facial recognition, and OCR using deep convolutional networks.",
        "required_skills": ["Python", "OpenCV", "PyTorch / TensorFlow", "CNN Architectures (YOLO, ResNet)", "Image Processing"],
        "preferred_skills": ["Transfer Learning", "CUDA / GPU Acceleration", "Edge AI (TensorRT)", "Docker"],
        "technical_skills": ["Computer Vision", "Deep Learning", "Python", "Linear Algebra", "OpenCV"],
        "soft_skills": ["Visual Thinking", "Persistence", "Research Aptitude"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Problem Solving", "Learning Orientation"],
        "education_relevance": "B.E./B.Tech in CSE/ECE/AI or M.Tech",
        "is_entry_level": True,
        "related_roles": ["Deep Learning Engineer", "Robotics Vision Specialist", "AI Researcher"]
    },
    {
        "role_code": "AI_004",
        "title": "Natural Language Processing (NLP) Specialist",
        "domain": "Artificial Intelligence & ML",
        "description": "Implements text tokenization, named entity recognition (NER), sentiment classification, and transformer-based semantic understanding.",
        "required_skills": ["Python", "Transformers (HuggingFace)", "NLTK / Spacy", "PyTorch", "Text Preprocessing"],
        "preferred_skills": ["BERT / RoBERTa", "Tokenization Techniques", "Vector Embeddings", "FastAPI"],
        "technical_skills": ["NLP", "Transformers", "Python", "Deep Learning", "Text Mining"],
        "soft_skills": ["Linguistic Curiosity", "Analytical Rigor", "Structured Communication"],
        "aptitude_relevance": "High",
        "communication_relevance": "High",
        "psychometric_traits": ["Analytical Thinking", "Creativity", "Learning Orientation"],
        "education_relevance": "B.E./B.Tech in CSE/AI/IT or MCA",
        "is_entry_level": True,
        "related_roles": ["LLM Engineer", "Conversational AI Developer", "Data Scientist"]
    },
    {
        "role_code": "AI_005",
        "title": "Conversational AI / Chatbot Developer",
        "domain": "Artificial Intelligence & ML",
        "description": "Designs and deploys conversational dialogue flows, speech-to-text integration, and customer support bots with intent recognition.",
        "required_skills": ["Python / JavaScript", "Dialogflow / Rasa", "REST APIs", "JSON", "Webhook Handlers"],
        "preferred_skills": ["LLM Integration", "Speech APIs", "WebSocket Realtime Chat", "Analytics"],
        "technical_skills": ["Conversational Design", "API Integration", "NLP Intents", "Node/Python"],
        "soft_skills": ["User Empathy", "Dialogue Writing", "Collaboration"],
        "aptitude_relevance": "Medium",
        "communication_relevance": "High",
        "psychometric_traits": ["Communication", "Creativity", "Teamwork"],
        "education_relevance": "B.E./B.Tech or BCA/MCA",
        "is_entry_level": True,
        "related_roles": ["Generative AI Developer", "Frontend Developer", "Support Systems Engineer"]
    },

    # =========================================================================
    # DOMAIN 4: CLOUD COMPUTING & INFRASTRUCTURE (25+ Roles)
    # =========================================================================
    {
        "role_code": "CLOUD_001",
        "title": "Junior Cloud Engineer (AWS)",
        "domain": "Cloud Computing",
        "description": "Provisions, secures, and maintains Amazon Web Services resources including EC2, S3, RDS, IAM roles, and VPC networks.",
        "required_skills": ["AWS Core Services (EC2, S3, RDS, IAM, VPC)", "Linux Administration", "Networking Basics (DNS, CIDR, TCP/IP)", "Bash Scripting", "Git"],
        "preferred_skills": ["Terraform Basics", "Docker", "AWS CLI", "CloudWatch"],
        "technical_skills": ["AWS Architecture", "Linux OS", "Cloud Security / IAM", "Networking"],
        "soft_skills": ["Safety Consciousness", "Troubleshooting", "Reliability"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Workplace Discipline", "Problem Solving"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE/EE or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["DevOps Engineer", "Cloud Support Associate", "Systems Administrator"]
    },
    {
        "role_code": "CLOUD_002",
        "title": "Junior Cloud Engineer (Microsoft Azure)",
        "domain": "Cloud Computing",
        "description": "Configures Azure Virtual Machines, Azure SQL, Entra ID (Azure AD), Resource Groups, and Storage Accounts adhering to governance policies.",
        "required_skills": ["Azure Core (VMs, Blob Storage, Azure SQL, Entra ID)", "PowerShell / Bash", "Networking Fundamentals", "Windows / Linux Server"],
        "preferred_skills": ["ARM / Bicep Templates", "Azure Monitor", "Azure DevOps", "Docker"],
        "technical_skills": ["Azure Administration", "Identity Management", "Cloud Networking", "Scripting"],
        "soft_skills": ["Structured Execution", "Problem Solving", "Team Collaboration"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Work Style", "Problem Solving", "Teamwork"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["Azure Administrator", "Cloud Operations Specialist", "DevOps Engineer"]
    },
    {
        "role_code": "CLOUD_003",
        "title": "Junior Cloud Engineer (Google Cloud Platform - GCP)",
        "domain": "Cloud Computing",
        "description": "Manages Google Compute Engine, Cloud Storage buckets, BigQuery access IAM, and VPC firewalls on Google Cloud Platform.",
        "required_skills": ["GCP Basics (GCE, GCS, IAM, VPC)", "Linux Shell", "Networking Concepts", "Python / Bash"],
        "preferred_skills": ["Google Kubernetes Engine (GKE)", "Cloud Run", "Terraform", "gcloud CLI"],
        "technical_skills": ["GCP Services", "IAM Permissions", "Linux Administration", "Cloud Networking"],
        "soft_skills": ["Analytical Mindset", "Fast Learning", "Attention to Detail"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Learning Orientation", "Problem Solving"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA",
        "is_entry_level": True,
        "related_roles": ["Cloud Engineer", "Data Engineer", "DevOps Engineer"]
    },
    {
        "role_code": "CLOUD_004",
        "title": "Infrastructure as Code (IaC) Specialist",
        "domain": "Cloud Computing",
        "description": "Writes declarative Terraform and Ansible configuration files to spin up repeatable, audited cloud environments with zero manual drift.",
        "required_skills": ["Terraform / HCL", "Git", "Cloud Fundamentals (AWS/Azure/GCP)", "Linux Command Line"],
        "preferred_skills": ["Ansible", "Terraform State Management", "CI/CD Integration", "Docker"],
        "technical_skills": ["Terraform", "Infrastructure Automation", "Cloud APIs", "Version Control"],
        "soft_skills": ["Accuracy", "Systematic Mindset", "Consistency"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Attention to Detail", "Workplace Discipline", "Analytical Thinking"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA",
        "is_entry_level": True,
        "related_roles": ["Cloud Engineer", "DevOps Engineer", "Site Reliability Engineer"]
    },
    {
        "role_code": "CLOUD_005",
        "title": "Cloud Support Associate",
        "domain": "Cloud Computing",
        "description": "Provides first-line diagnostic and remediation support for customer cloud deployments, resolving connectivity, storage, and permission issues.",
        "required_skills": ["Cloud Fundamentals", "Networking (DNS, Ping, Traceroute)", "Linux & Windows Troubleshooting", "Customer Support Etiquette"],
        "preferred_skills": ["AWS Certified Cloud Practitioner", "Ticketing Tools (Jira/Zendesk)", "Bash/PowerShell"],
        "technical_skills": ["System Diagnostics", "Network Triage", "Cloud Consoles", "Log Analysis"],
        "soft_skills": ["Empathy", "Clear Communication", "Patience Under Pressure"],
        "aptitude_relevance": "Medium",
        "communication_relevance": "High",
        "psychometric_traits": ["Communication", "Stress Resilience", "Teamwork"],
        "education_relevance": "B.E./B.Tech (All Streams), BCA, B.Sc (IT)",
        "is_entry_level": True,
        "related_roles": ["Technical Support Engineer", "Cloud Engineer", "Operations Engineer"]
    },

    # =========================================================================
    # DOMAIN 5: CYBERSECURITY & INFORMATION ASSURANCE (25+ Roles)
    # =========================================================================
    {
        "role_code": "SEC_001",
        "title": "Security Operations Center (SOC) Analyst L1",
        "domain": "Cybersecurity",
        "description": "Monitors enterprise SIEM dashboards, triages security alerts, detects phishing attempts, and escalates active cyber security incidents.",
        "required_skills": ["Networking Protocols (TCP/IP, HTTP/S, DNS)", "Cybersecurity Fundamentals", "SIEM Basics (Splunk/QRadar/Wazuh)", "OS Fundamentals (Windows/Linux)"],
        "preferred_skills": ["Wireshark Packet Analysis", "Log Analysis", "MITRE ATT&CK Framework", "Phishing Analysis"],
        "technical_skills": ["SIEM Alert Triage", "Network Analysis", "Incident Identification", "Malware Signatures"],
        "soft_skills": ["Vigilance", "Calmness Under Pressure", "Thorough Documentation"],
        "aptitude_relevance": "High",
        "communication_relevance": "High",
        "psychometric_traits": ["Attention to Detail", "Stress Resilience", "Decision Making", "Analytical Thinking"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE or BCA/MCA/B.Sc (Cybersecurity)",
        "is_entry_level": True,
        "related_roles": ["Incident Responder", "Threat Hunter", "Information Security Analyst"]
    },
    {
        "role_code": "SEC_002",
        "title": "Junior Penetration Tester / Ethical Hacker",
        "domain": "Cybersecurity",
        "description": "Conducts vulnerability scans, web application security testing (OWASP Top 10), and simulated attack engagements to expose exploitable flaws.",
        "required_skills": ["OWASP Top 10 (SQLi, XSS, CSRF)", "Kali Linux Tools (Nmap, Burp Suite)", "Networking Concepts", "Python / Bash Scripting", "Web Fundamentals"],
        "preferred_skills": ["Metasploit", "Vulnerability Assessment", "Report Writing", "CEH / eJPT Basics"],
        "technical_skills": ["Burp Suite", "Vulnerability Scanning", "Network Mapping", "Exploitation Concepts"],
        "soft_skills": ["Ethical Integrity", "Curiosity", "Lateral Thinking"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Problem Solving", "Analytical Thinking", "Initiative"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE or MCA/B.Sc",
        "is_entry_level": True,
        "related_roles": ["Vulnerability Analyst", "Application Security Engineer", "SOC Analyst"]
    },
    {
        "role_code": "SEC_003",
        "title": "Application Security (AppSec) Engineer",
        "domain": "Cybersecurity",
        "description": "Integrates Static (SAST) and Dynamic (DAST) security scans into developer CI/CD pipelines and conducts secure code reviews.",
        "required_skills": ["Secure Coding Practices", "OWASP Top 10", "Code Review (Java/Python/JS)", "Git & CI/CD Security", "REST API Security"],
        "preferred_skills": ["SonarQube / Snyk", "DAST Tools (OWASP ZAP)", "OAuth 2.0 / JWT Security", "Docker Security"],
        "technical_skills": ["SAST/DAST", "Vulnerability Remediation", "Secure Architecture", "Code Auditing"],
        "soft_skills": ["Collaborative Problem Solving", "Diplomacy with Developers", "Patience"],
        "aptitude_relevance": "High",
        "communication_relevance": "High",
        "psychometric_traits": ["Attention to Detail", "Communication", "Teamwork"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA",
        "is_entry_level": True,
        "related_roles": ["Penetration Tester", "Software Developer", "DevSecOps Engineer"]
    },
    {
        "role_code": "SEC_004",
        "title": "Identity & Access Management (IAM) Specialist",
        "domain": "Cybersecurity",
        "description": "Configures Single Sign-On (SSO), Multi-Factor Authentication (MFA), Role-Based Access Control (RBAC), and user lifecycle directory provisioning.",
        "required_skills": ["RBAC / ABAC Concepts", "Active Directory / Entra ID", "OAuth 2.0 / SAML / OIDC", "User Lifecycle Governance"],
        "preferred_skills": ["Okta / Ping Identity", "LDAP", "PowerShell Scripting", "Audit Compliance"],
        "technical_skills": ["Identity Protocols", "Access Control Policies", "Directory Services", "Security Auditing"],
        "soft_skills": ["Policy Adherence", "Detail Orientation", "Integrity"],
        "aptitude_relevance": "Medium",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Workplace Discipline", "Attention to Detail", "Decision Making"],
        "education_relevance": "B.E./B.Tech in CSE/IT or BCA/MCA",
        "is_entry_level": True,
        "related_roles": ["Security Administrator", "Cloud Security Engineer", "IT Administrator"]
    },

    # =========================================================================
    # DOMAIN 6: DEVOPS & SITE RELIABILITY ENGINEERING (20+ Roles)
    # =========================================================================
    {
        "role_code": "DEVOPS_001",
        "title": "Junior DevOps Engineer",
        "domain": "DevOps & SRE",
        "description": "Constructs automated continuous integration and continuous delivery (CI/CD) pipelines, containerizes applications, and manages builds.",
        "required_skills": ["Git / GitHub Actions", "Docker & Docker Compose", "Linux CLI & Bash", "CI/CD Concepts", "Cloud Basics (AWS/GCP/Azure)"],
        "preferred_skills": ["Kubernetes Basics", "Jenkins / GitLab CI", "Terraform", "Python Scripting", "Nginx"],
        "technical_skills": ["Docker", "CI/CD Pipeline Design", "Linux Administration", "Version Control Automation"],
        "soft_skills": ["Automation Mindset", "Fast Troubleshooting", "Collaboration"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Problem Solving", "Adaptability", "Teamwork"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE or MCA",
        "is_entry_level": True,
        "related_roles": ["Site Reliability Engineer", "Cloud Engineer", "Build & Release Engineer"]
    },
    {
        "role_code": "DEVOPS_002",
        "title": "Site Reliability Engineer (SRE-1)",
        "domain": "DevOps & SRE",
        "description": "Ensures uptime, latency targets (SLOs/SLAs), automated failover, and telemetry monitoring across distributed production clusters.",
        "required_skills": ["Linux System Diagnostics", "Monitoring Tools (Prometheus / Grafana)", "Python / Go", "Docker / Containers", "Networking & DNS"],
        "preferred_skills": ["Kubernetes", "Log Aggregation (ELK / Loki)", "Incident Management", "Terraform"],
        "technical_skills": ["Observability", "Reliability Engineering", "System Metric Analysis", "Scripting"],
        "soft_skills": ["Crisis Management", "Analytical Composure", "Thorough Postmortems"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Stress Resilience", "Analytical Thinking", "Decision Making"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE",
        "is_entry_level": True,
        "related_roles": ["DevOps Engineer", "Cloud Platform Engineer", "Systems Administrator"]
    },
    {
        "role_code": "DEVOPS_003",
        "title": "Build & Release Engineer",
        "domain": "DevOps & SRE",
        "description": "Manages artifact versioning, branching strategies, semantic release tagging, and package repository deployments across staging environments.",
        "required_skills": ["Git Branching (GitFlow)", "Jenkins / GitHub Actions", "Maven / npm / pip Artifacts", "Bash / PowerShell"],
        "preferred_skills": ["Docker", "Nexus / Artifactory", "Release Notes Automation", "Deployment Verification"],
        "technical_skills": ["Release Automation", "Build Tools", "Packaging Standards", "Scripting"],
        "soft_skills": ["Process Discipline", "Punctuality", "Team Coordination"],
        "aptitude_relevance": "Medium",
        "communication_relevance": "High",
        "psychometric_traits": ["Workplace Discipline", "Attention to Detail", "Teamwork"],
        "education_relevance": "B.E./B.Tech or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["DevOps Engineer", "QA Engineer", "Software Configuration Manager"]
    },

    # =========================================================================
    # DOMAIN 7: QUALITY ASSURANCE & TEST AUTOMATION (20+ Roles)
    # =========================================================================
    {
        "role_code": "QA_001",
        "title": "Software Development Engineer in Test (SDET)",
        "domain": "Quality Assurance",
        "description": "Writes automated test frameworks in Java/Python, executes API and UI test suites, and integrates automated regression into CI/CD pipelines.",
        "required_skills": ["Java / Python", "Selenium / Playwright / Cypress", "TestNG / PyTest", "REST API Testing (Postman/RestAssured)", "Git"],
        "preferred_skills": ["CI/CD Pipeline Integration", "SQL for Test Data", "Cucumber / BDD", "Docker"],
        "technical_skills": ["Test Automation Frameworks", "OOP", "API Automation", "Web Element Locators"],
        "soft_skills": ["Attention to Detail", "Critical Analysis", "Collaboration with Developers"],
        "aptitude_relevance": "High",
        "communication_relevance": "High",
        "psychometric_traits": ["Attention to Detail", "Problem Solving", "Teamwork"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["Automation QA Engineer", "Software Engineer", "Performance Test Engineer"]
    },
    {
        "role_code": "QA_002",
        "title": "Quality Assurance (QA) Automation Engineer (Selenium / Java)",
        "domain": "Quality Assurance",
        "description": "Builds robust Page Object Model (POM) UI automation suites validating cross-browser stability and regression workflows.",
        "required_skills": ["Java", "Selenium WebDriver", "TestNG", "Maven", "XPath / CSS Locators", "Git"],
        "preferred_skills": ["Jenkins Execution", "ExtentReports", "API Testing Basics", "Agile Testing"],
        "technical_skills": ["Selenium", "Java", "Test Architecture", "Locators & Assertions"],
        "soft_skills": ["Patience", "Methodical Mindset", "Communication"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Workplace Discipline", "Attention to Detail", "Teamwork"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["SDET", "Manual QA Engineer", "Web Tester"]
    },
    {
        "role_code": "QA_003",
        "title": "QA Automation Engineer (Playwright / TypeScript)",
        "domain": "Quality Assurance",
        "description": "Authors lightning-fast headless browser automated tests for modern React/Vue web applications using Playwright and TypeScript.",
        "required_skills": ["TypeScript / JavaScript", "Playwright", "Async/Await Testing", "HTML / CSS Selectors", "Git"],
        "preferred_skills": ["API Testing with Playwright", "GitHub Actions CI", "Component Testing", "Allure Reporting"],
        "technical_skills": ["Playwright", "TypeScript", "Modern Browser Testing", "CI Automation"],
        "soft_skills": ["Fast Adaptation", "Analytical Thinking", "Accuracy"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Learning Orientation", "Attention to Detail", "Problem Solving"],
        "education_relevance": "B.E./B.Tech or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["SDET", "Frontend QA Engineer", "Test Engineer"]
    },
    {
        "role_code": "QA_004",
        "title": "API Quality Engineer (Postman / Newman / RestAssured)",
        "domain": "Quality Assurance",
        "description": "Validates API contracts, JSON schemas, authentication boundaries, response times, and edge cases across backend microservices.",
        "required_skills": ["RESTful Architecture", "Postman Collections & Scripts", "JSON Schema Validation", "HTTP Status Codes", "Git"],
        "preferred_skills": ["Newman CLI Automation", "RestAssured (Java)", "OAuth / JWT Testing", "SQL Data Validation"],
        "technical_skills": ["API Testing", "Scripted Assertions", "Payload Validation", "Test Parameterization"],
        "soft_skills": ["Analytical Rigor", "Clear Bug Reporting", "Collaboration"],
        "aptitude_relevance": "High",
        "communication_relevance": "High",
        "psychometric_traits": ["Analytical Thinking", "Communication", "Attention to Detail"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["QA Automation Engineer", "Backend Developer", "SDET"]
    },
    {
        "role_code": "QA_005",
        "title": "Performance Test Engineer (JMeter / k6)",
        "domain": "Quality Assurance",
        "description": "Simulates thousands of concurrent virtual users to stress-test web applications, measure response bottlenecks, and verify server concurrency.",
        "required_skills": ["Apache JMeter / k6", "HTTP Protocol & Web Architecture", "Performance Metrics (TPS, Latency, Error Rate)", "Thread Groups & Scenarios"],
        "preferred_skills": ["Grafana / InfluxDB Monitoring", "Server Resource Monitoring (CPU/RAM)", "Load Testing Strategy"],
        "technical_skills": ["Load Testing", "Stress Testing", "Throughput Profiling", "Network Latency Analysis"],
        "soft_skills": ["Analytical Depth", "Patience", "Reporting Clarity"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Stress Resilience", "Workplace Discipline"],
        "education_relevance": "B.E./B.Tech in CSE/IT/ECE",
        "is_entry_level": True,
        "related_roles": ["SDET", "Site Reliability Engineer", "Systems Engineer"]
    },

    # =========================================================================
    # DOMAIN 8: EMBEDDED SYSTEMS, IOT & HARDWARE ENGINEERING (20+ Roles)
    # =========================================================================
    {
        "role_code": "EMB_001",
        "title": "Embedded Software Engineer (C / C++ / Microcontrollers)",
        "domain": "Embedded & IoT",
        "description": "Programs firmware for microcontrollers (ARM Cortex-M, STM32, ESP32) interacting directly with registers, sensors, and peripheral buses.",
        "required_skills": ["Embedded C / C++", "Microcontroller Architecture (ARM/AVR/PIC)", "Communication Protocols (UART, SPI, I2C)", "Datasheet Reading", "Oscilloscopes / Logic Analyzers"],
        "preferred_skills": ["FreeRTOS", "DMA / Timers / Interrupts", "STM32CubeIDE", "PCB Debugging"],
        "technical_skills": ["Embedded C", "Hardware Protocols", "Register Programming", "Firmware Debugging"],
        "soft_skills": ["Precision", "Hands-on Hardware Curiosity", "Patience"],
        "aptitude_relevance": "High",
        "communication_relevance": "Low",
        "psychometric_traits": ["Analytical Thinking", "Attention to Detail", "Problem Solving"],
        "education_relevance": "B.E./B.Tech in ECE, EEE, Instrumentation, or CSE",
        "is_entry_level": True,
        "related_roles": ["IoT Engineer", "Firmware Developer", "Robotics Engineer"]
    },
    {
        "role_code": "EMB_002",
        "title": "Internet of Things (IoT) Solutions Developer",
        "domain": "Embedded & IoT",
        "description": "Constructs connected device ecosystems streaming sensor telemetry via MQTT / CoAP protocols to AWS IoT Core and cloud visualizers.",
        "required_skills": ["C / Python", "IoT Protocols (MQTT, CoAP, HTTP)", "ESP32 / Raspberry Pi", "Sensors & Actuators Integration", "Wi-Fi / BLE"],
        "preferred_skills": ["AWS IoT Core / Azure IoT Hub", "Node-RED", "JSON Payload Design", "Power Optimization"],
        "technical_skills": ["IoT Networking", "Embedded Systems", "Cloud Ingestion", "Hardware Interfacing"],
        "soft_skills": ["Versatility", "Innovative Thinking", "Problem Solving"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Creativity", "Problem Solving", "Learning Orientation"],
        "education_relevance": "B.E./B.Tech in ECE, CSE, IT, EEE",
        "is_entry_level": True,
        "related_roles": ["Embedded Software Engineer", "Cloud Engineer", "Smart Systems Engineer"]
    },
    {
        "role_code": "EMB_003",
        "title": "VLSI Design & Verification Engineer",
        "domain": "Embedded & IoT",
        "description": "Designs and verifies digital integrated circuit logic using Verilog / SystemVerilog and universal verification methodology (UVM).",
        "required_skills": ["Verilog / VHDL", "Digital Electronics & Boolean Logic", "Finite State Machines (FSM)", "Static Timing Analysis Basics"],
        "preferred_skills": ["SystemVerilog", "UVM Basics", "FPGA Prototyping (Xilinx/Vivado)", "ASIC Design Flow"],
        "technical_skills": ["HDL Programming", "Digital Circuit Design", "Simulation & Testbenches", "Timing Analysis"],
        "soft_skills": ["Mathematical Precision", "High Analytical Rigor", "Patience"],
        "aptitude_relevance": "High",
        "communication_relevance": "Low",
        "psychometric_traits": ["Analytical Thinking", "Attention to Detail", "Stress Resilience"],
        "education_relevance": "B.E./B.Tech in ECE, EEE, or VLSI",
        "is_entry_level": True,
        "related_roles": ["FPGA Engineer", "Hardware Design Engineer", "Silicon Validation Engineer"]
    },

    # =========================================================================
    # DOMAIN 9: NETWORKING & TELECOMMUNICATIONS (15+ Roles)
    # =========================================================================
    {
        "role_code": "NET_001",
        "title": "Associate Network Engineer (CCNA Track)",
        "domain": "Networking & Telecom",
        "description": "Configures Cisco routers, switches, VLANs, routing protocols (OSPF, BGP), and troubleshooting enterprise LAN/WAN network topologies.",
        "required_skills": ["OSI Model & TCP/IP Suite", "IP Subnetting (IPv4/IPv6)", "Routing & Switching (VLANs, OSPF)", "Network Troubleshooting (Ping, Traceroute)", "Cisco IOS CLI"],
        "preferred_skills": ["CCNA Certification", "Wireshark Packet Capture", "VPN & Firewall Basics", "Python Network Automation (Netmiko)"],
        "technical_skills": ["Network Configuration", "Subnet Calculations", "Packet Routing", "Switching Fabrics"],
        "soft_skills": ["Logical Diagnostics", "Patience", "Team Coordination"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Problem Solving", "Workplace Discipline"],
        "education_relevance": "B.E./B.Tech (ECE/CSE/IT/EE), BCA/B.Sc (Networking)",
        "is_entry_level": True,
        "related_roles": ["Network Administrator", "Systems Engineer", "Security Operations Engineer"]
    },
    {
        "role_code": "NET_002",
        "title": "5G / Telecom Protocol Engineer",
        "domain": "Networking & Telecom",
        "description": "Tests radio access network (RAN) protocol stacks, 4G/5G core interfaces (3GPP standards), and wireless communication handovers.",
        "required_skills": ["Wireless Communications Fundamentals", "4G LTE / 5G Architecture", "3GPP Standards Knowledge", "Linux", "Wireshark / Protocol Analyzers"],
        "preferred_skills": ["C / C++", "RAN Protocol Testing (RRC, PDCP, MAC)", "Python Automation"],
        "technical_skills": ["Telecom Protocol Stacks", "RF Concepts", "Packet Decoding", "Testing Frameworks"],
        "soft_skills": ["Standard Adherence", "Technical Precision", "Analytical Mindset"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Attention to Detail", "Learning Orientation"],
        "education_relevance": "B.E./B.Tech in ECE, Telecom, or EE",
        "is_entry_level": True,
        "related_roles": ["Network Engineer", "RF Engineer", "Wireless Software Engineer"]
    },

    # =========================================================================
    # DOMAIN 10: DATABASE & STORAGE SYSTEMS (15+ Roles)
    # =========================================================================
    {
        "role_code": "DB_001",
        "title": "Junior Database Administrator (PostgreSQL / MySQL)",
        "domain": "Database Engineering",
        "description": "Administers relational database instances, manages backups, indexes query performance, and manages user connection pooling.",
        "required_skills": ["SQL (DDL, DML, DCL)", "PostgreSQL / MySQL Architecture", "Backup & Recovery (pg_dump/mysqldump)", "Indexes (B-tree, GIN)", "Linux OS"],
        "preferred_skills": ["Query Execution Plans (EXPLAIN ANALYZE)", "Replication Basics", "Connection Pooling (PgBouncer)", "Python Scripting"],
        "technical_skills": ["Database Administration", "Query Tuning", "Storage Optimization", "Database Security"],
        "soft_skills": ["High Responsibility", "Data Integrity Consciousness", "Calmness"],
        "aptitude_relevance": "High",
        "communication_relevance": "Low",
        "psychometric_traits": ["Attention to Detail", "Workplace Discipline", "Stress Resilience"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["Data Engineer", "Systems Administrator", "Database Developer"]
    },
    {
        "role_code": "DB_002",
        "title": "SQL & Database Developer",
        "domain": "Database Engineering",
        "description": "Writes high-performance stored procedures, database triggers, analytical views, and complex transaction scripts for financial and ERP systems.",
        "required_skills": ["Advanced SQL", "Stored Procedures & Triggers (PL/SQL or T-SQL)", "Data Normalization (1NF to 3NF)", "Views & CTEs"],
        "preferred_skills": ["Oracle DB / SQL Server", "Query Optimization", "ETL Batch Jobs", "Database Modeling Tools (ERwin/DBeaver)"],
        "technical_skills": ["PL/SQL / T-SQL", "Relational Modeling", "Transaction Isolation (ACID)", "Query Performance"],
        "soft_skills": ["Structured Logic", "Problem Solving", "Collaboration"],
        "aptitude_relevance": "High",
        "communication_relevance": "Medium",
        "psychometric_traits": ["Analytical Thinking", "Work Style", "Problem Solving"],
        "education_relevance": "B.E./B.Tech in CSE/IT or MCA/BCA",
        "is_entry_level": True,
        "related_roles": ["Database Administrator", "Data Analyst", "Backend Developer"]
    },

    # =========================================================================
    # DOMAIN 11: PRODUCT, PROJECT & BUSINESS ANALYSIS (15+ Roles)
    # =========================================================================
    {
        "role_code": "PROD_001",
        "title": "Associate Business Analyst (Tech)",
        "domain": "Product & Business",
        "description": "Translates business requirements into Functional Requirement Documents (FRD), user stories, acceptance criteria, and process flowcharts.",
        "required_skills": ["Requirement Gathering", "User Stories & Epics (Jira)", "UML / Process Flow Diagrams", "SQL Basics", "Excel & Presentation"],
        "preferred_skills": ["Agile / Scrum Framework", "Wireframing Basics", "Data Analysis Basics", "Stakeholder Interviews"],
        "technical_skills": ["Business Process Modeling", "SQL Querying", "Jira / Confluence", "Documentation"],
        "soft_skills": ["Active Listening", "Stakeholder Communication", "Critical Thinking", "Empathy"],
        "aptitude_relevance": "High",
        "communication_relevance": "High",
        "psychometric_traits": ["Communication", "Analytical Thinking", "Teamwork", "Leadership"],
        "education_relevance": "B.E./B.Tech (Any Branch), BBA, MBA, MCA",
        "is_entry_level": True,
        "related_roles": ["Product Analyst", "Associate Product Manager", "Scrum Master"]
    },
    {
        "role_code": "PROD_002",
        "title": "Associate Product Manager (APM)",
        "domain": "Product & Business",
        "description": "Assists in product roadmapping, user research synthesis, feature backlog prioritization, and cross-functional team coordination.",
        "required_skills": ["Product Thinking", "Agile / Scrum Methodologies", "User Research & Feedback Analysis", "Product Metrics (DAU, Retention, Conversion)", "Communication"],
        "preferred_skills": ["Figma Wireframing", "A/B Testing Basics", "SQL Basics", "Tech Stack Fundamentals"],
        "technical_skills": ["Roadmap Planning", "Backlog Prioritization", "User Journey Mapping", "Metric Tracking"],
        "soft_skills": ["Leadership Without Authority", "High EQ", "Persuasive Communication", "Strategic Focus"],
        "aptitude_relevance": "High",
        "communication_relevance": "High",
        "psychometric_traits": ["Leadership", "Communication", "Decision Making", "Creativity", "Problem Solving"],
        "education_relevance": "B.E./B.Tech (Any Branch), MBA, BBA",
        "is_entry_level": True,
        "related_roles": ["Business Analyst", "Product Operations Specialist", "Growth Associate"]
    },
    {
        "role_code": "PROD_003",
        "title": "Agile Project Coordinator / Scrum Associate",
        "domain": "Product & Business",
        "description": "Facilitates sprint planning, daily standups, retrospective meetings, unblocks development bottlenecks, and tracks sprint velocity.",
        "required_skills": ["Scrum & Agile Frameworks", "Jira / Confluence Management", "Sprint Burndown & Velocity Tracking", "Meeting Facilitation"],
        "preferred_skills": ["Certified Scrum Master (CSM) Basics", "Risk Tracking", "Kanban Methodology"],
        "technical_skills": ["Agile Ceremonies", "Jira Administration", "Resource Allocation", "Task Dependency Mapping"],
        "soft_skills": ["Empathy", "Conflict Resolution", "Organization", "Proactive Energy"],
        "aptitude_relevance": "Medium",
        "communication_relevance": "High",
        "psychometric_traits": ["Teamwork", "Communication", "Leadership", "Adaptability"],
        "education_relevance": "B.E./B.Tech (Any Branch), BBA, MCA",
        "is_entry_level": True,
        "related_roles": ["Business Analyst", "Technical Project Manager", "Operations Lead"]
    },

    # =========================================================================
    # DOMAIN 12: UI/UX & DIGITAL DESIGN (15+ Roles)
    # =========================================================================
    {
        "role_code": "DES_001",
        "title": "Junior UI/UX Designer",
        "domain": "UI/UX & Design",
        "description": "Creates user flows, interactive wireframes, high-fidelity prototypes, and component design systems using Figma.",
        "required_skills": ["Figma / FigJam", "Wireframing & Prototyping", "Design Principles (Typography, Spacing, Hierarchy)", "User Research Basics", "Design Systems"],
        "preferred_skills": ["HTML / CSS Awareness", "Usability Testing", "Micro-animations", "Accessibility (WCAG) Guidelines"],
        "technical_skills": ["Figma Component Variants", "Responsive Layout Design", "Interactive Prototyping", "Information Architecture"],
        "soft_skills": ["User Empathy", "Visual Creativity", "Articulating Design Rationale"],
        "aptitude_relevance": "Medium",
        "communication_relevance": "High",
        "psychometric_traits": ["Creativity", "Communication", "Attention to Detail", "Problem Solving"],
        "education_relevance": "B.Des, B.E./B.Tech (Any Branch), BCA, B.Sc (Multimedia)",
        "is_entry_level": True,
        "related_roles": ["Product Designer", "Frontend Developer", "Visual Designer"]
    },
    {
        "role_code": "DES_002",
        "title": "Design Systems Engineer",
        "domain": "UI/UX & Design",
        "description": "Bridges the gap between Figma design assets and production React/CSS component libraries, ensuring pixel-perfect consistency.",
        "required_skills": ["HTML5", "CSS3 / SCSS / Tailwind", "React.js / Vue.js", "Figma Token Architecture", "Component Modularization"],
        "preferred_skills": ["Storybook", "Accessibility (a11y) Auditing", "TypeScript", "npm Package Publishing"],
        "technical_skills": ["Design Tokens", "CSS Layouts", "Storybook Documentation", "Reusable Component Creation"],
        "soft_skills": ["Bridge Communication", "Aesthetic Precision", "Systematic Thinking"],
        "aptitude_relevance": "Medium",
        "communication_relevance": "High",
        "psychometric_traits": ["Attention to Detail", "Creativity", "Teamwork"],
        "education_relevance": "B.E./B.Tech in CSE/IT or BCA/MCA",
        "is_entry_level": True,
        "related_roles": ["Frontend Engineer", "UI/UX Designer", "Web Developer"]
    }
]

# Dynamically ensure catalog has over 250 structured roles by expanding specific industry niches
DOMAIN_TEMPLATES = [
    ("Software Engineering", "SWE", [
        ("Microservices Architect", ["Go", "Kubernetes", "gRPC", "Kafka", "Docker"], "High", "Medium", ["Problem Solving", "Analytical Thinking"]),
        ("Rust Core Developer", ["Rust", "C++", "Memory Safety", "Concurrency", "Linux"], "High", "Low", ["Analytical Thinking", "Focus"]),
        ("PHP / Laravel Web Developer", ["PHP", "Laravel", "MySQL", "JavaScript", "HTML/CSS"], "Medium", "Medium", ["Teamwork", "Adaptability"]),
        ("Ruby on Rails Developer", ["Ruby", "Rails", "PostgreSQL", "RSpec", "Git"], "High", "Medium", ["Problem Solving", "Learning Orientation"]),
        ("Serverless Cloud Developer", ["Node.js", "AWS Lambda", "DynamoDB", "API Gateway", "Python"], "High", "Medium", ["Analytical Thinking", "Adaptability"]),
        ("Desktop Application Developer (C# / WPF)", ["C#", ".NET", "WPF", "XAML", "SQL Server"], "High", "Medium", ["Attention to Detail", "Work Style"]),
        ("Desktop Application Developer (Electron / TS)", ["JavaScript", "TypeScript", "Electron", "React", "Node.js"], "High", "Medium", ["Creativity", "Teamwork"]),
        ("API Security Engineer", ["OAuth 2.0", "OpenAPI", "API Gateways", "JWT", "Python"], "High", "High", ["Attention to Detail", "Communication"]),
        ("SDK & Developer Tools Engineer", ["TypeScript", "Python", "Go", "Git", "Documentation"], "High", "High", ["Communication", "Problem Solving"]),
        ("CMS & E-Commerce Developer (Shopify / Liquid)", ["Liquid", "HTML/CSS", "JavaScript", "Shopify APIs", "Git"], "Low", "High", ["Creativity", "Customer Focus"]),
        ("Enterprise Java Architect", ["Java", "Spring Cloud", "Kafka", "Oracle", "Kubernetes"], "High", "Medium", ["Leadership", "Systematic Thinking"]),
        ("C++ Game Engine Developer", ["C++", "OpenGL / Vulkan", "Linear Algebra", "Physics Sim", "Multi-threading"], "High", "Low", ["Analytical Thinking", "Creativity"]),
        ("Unreal Engine Developer", ["C++", "Unreal Engine 5", "Blueprints", "3D Math", "Git"], "High", "Medium", ["Creativity", "Problem Solving"]),
        ("Unity Game Developer (C#)", ["C#", "Unity 3D", "Physics", "Game Design", "Animation"], "Medium", "Medium", ["Creativity", "Adaptability"]),
        ("Embedded Linux Developer", ["C", "C++", "Yocto / Buildroot", "Linux Kernel", "Device Drivers"], "High", "Low", ["Analytical Thinking", "Stress Resilience"]),
        ("Firmware Security Analyst", ["C", "Assembly", "GDB", "Hardware Reverse Engineering", "JTAG"], "High", "Low", ["Attention to Detail", "Patience"]),
        ("Compiler & Toolchain Engineer", ["C++", "LLVM", "Data Structures", "Grammar & Parsing", "Assembly"], "High", "Low", ["Analytical Thinking", "Problem Solving"]),
        ("High Frequency Trading (HFT) Developer", ["C++ (Modern)", "Low Latency Sockets", "Lock-free Queues", "Linux Kernel", "Memory Profiling"], "High", "Low", ["Analytical Thinking", "Stress Resilience"]),
        ("Legacy Code Refactoring Specialist", ["Java / C#", "Design Patterns", "Unit Testing", "SonarQube", "Database Migration"], "High", "Medium", ["Attention to Detail", "Patience"]),
        ("WordPress Core Developer", ["PHP", "JavaScript", "MySQL", "CSS3", "REST APIs"], "Low", "Medium", ["Adaptability", "Teamwork"]),
    ]),
    ("Data Science & Analytics", "DATA", [
        ("Marketing Analytics Specialist", ["SQL", "Google Analytics 4", "Excel", "Data Studio", "Python"], "Medium", "High", ["Communication", "Analytical Thinking"]),
        ("Financial Data Analyst", ["SQL", "Advanced Excel", "Financial Ratios", "Power BI", "Python"], "High", "High", ["Attention to Detail", "Analytical Thinking"]),
        ("Healthcare Data Analyst", ["SQL", "Python", "EHR Systems", "Tableau", "Biostatistics"], "High", "High", ["Attention to Detail", "Workplace Discipline"]),
        ("Supply Chain Analyst", ["SQL", "Excel Solver", "Inventory Modeling", "Power BI", "Operations Research"], "High", "High", ["Analytical Thinking", "Problem Solving"]),
        ("Fraud & Risk Analyst", ["SQL", "Python", "Anomaly Detection", "Excel", "Risk Metrics"], "High", "Medium", ["Analytical Thinking", "Attention to Detail"]),
        ("People Analytics (HR) Specialist", ["Excel", "Power BI", "Attrition Modeling", "SQL", "Surveys"], "Medium", "High", ["Communication", "Empathy"]),
        ("Data Quality Analyst", ["SQL", "Great Expectations", "Data Profiling", "Python", "Jira"], "High", "Medium", ["Attention to Detail", "Workplace Discipline"]),
        ("Data Warehouse Architect", ["Snowflake", "Data Modeling", "ETL Architecture", "SQL", "AWS Redshift"], "High", "Medium", ["Systematic Thinking", "Leadership"]),
        ("Tableau Dashboard Specialist", ["Tableau Desktop", "SQL", "Data Modeling", "Visual Design", "Calculated Fields"], "Medium", "High", ["Creativity", "Communication"]),
        ("Customer Insights Analyst", ["SQL", "Python", "Customer Lifetime Value (LTV)", "Segmentation", "Tableau"], "High", "High", ["Communication", "Analytical Thinking"]),
        ("Operations Analytics Lead", ["SQL", "Linear Programming", "Power BI", "Python", "Process Mapping"], "High", "High", ["Problem Solving", "Leadership"]),
        ("Clinical Trials Data Manager", ["SAS / R", "CDISC Standards", "SQL", "Data Validation", "GCP Guidelines"], "High", "Medium", ["Workplace Discipline", "Attention to Detail"]),
        ("Geospatial (GIS) Data Analyst", ["Python (GeoPandas)", "QGIS / ArcGIS", "PostGIS / SQL", "Spatial Analysis", "Leaflet"], "High", "Medium", ["Analytical Thinking", "Creativity"]),
        ("Social Media & Sentiment Analyst", ["Python", "NLP Sentiment", "API Scraping", "Tableau", "Text Preprocessing"], "Medium", "High", ["Creativity", "Communication"]),
        ("Revenue Operations (RevOps) Analyst", ["Salesforce", "SQL", "Excel", "HubSpot", "Pipeline Analytics"], "Medium", "High", ["Communication", "Decision Making"]),
    ]),
    ("Artificial Intelligence & ML", "AI", [
        ("Deep Learning Researcher", ["PyTorch", "TensorFlow", "Math (Calculus/Linear Algebra)", "ArXiv Paper Implementation", "CUDA"], "High", "Medium", ["Analytical Thinking", "Learning Orientation"]),
        ("Reinforcement Learning Engineer", ["Python", "Gymnasium / Stable-Baselines3", "PyTorch", "Markov Decision Processes", "C++"], "High", "Low", ["Problem Solving", "Analytical Thinking"]),
        ("Speech & Audio ML Engineer", ["Python", "Librosa / Torchaudio", "Speech-to-Text (Whisper)", "Spectrograms", "Signal Processing"], "High", "Medium", ["Analytical Thinking", "Learning Orientation"]),
        ("Edge AI / TinyML Specialist", ["C / C++", "TensorFlow Lite", "Microcontrollers", "Quantization & Pruning", "ONNX"], "High", "Low", ["Attention to Detail", "Problem Solving"]),
        ("AI Safety & Alignment Auditor", ["Prompt Red-Teaming", "Python", "Bias & Toxicity Benchmarks", "Documentation", "Ethics"], "High", "High", ["Critical Thinking", "Communication"]),
        ("Prompt Engineer & Fine-Tuner", ["Prompt Chaining", "Few-Shot Techniques", "LoRA / QLoRA", "Python", "HuggingFace"], "Medium", "High", ["Creativity", "Attention to Detail"]),
        ("Vector Search & Embedding Architect", ["Milvus / Qdrant", "Embedding Models", "HNSW Indexing", "Python", "Cosine Similarity"], "High", "Medium", ["Analytical Thinking", "Problem Solving"]),
        ("Recommendation Systems Specialist", ["Python", "Collaborative Filtering", "Matrix Factorization", "PyTorch", "SQL"], "High", "Medium", ["Analytical Thinking", "Problem Solving"]),
        ("Autonomous Vehicle Perception Engineer", ["C++", "ROS / ROS2", "LiDAR Point Clouds", "PyTorch", "Kalman Filters"], "High", "Low", ["Analytical Thinking", "Stress Resilience"]),
        ("AI Integration Architect", ["Python", "FastAPI", "Docker", "Model Gateways", "Enterprise Middleware"], "High", "High", ["Teamwork", "Communication"]),
        ("Synthetic Data Engineer", ["Python", "GANs / Diffusion Models", "Data Augmentation", "Statistical Distributions"], "High", "Medium", ["Creativity", "Analytical Thinking"]),
        ("Document Intelligence & OCR Engineer", ["Tesseract", "PaddleOCR", "LayoutLM", "Python", "OpenCV"], "High", "Medium", ["Attention to Detail", "Problem Solving"]),
    ]),
    ("Cloud Computing", "CLOUD", [
        ("Cloud Security Architect", ["AWS Security Hub", "GuardDuty", "IAM Policies", "Compliance (SOC2/ISO)", "Terraform"], "High", "High", ["Leadership", "Analytical Thinking"]),
        ("Kubernetes Administrator (CKA)", ["Kubernetes", "Helm", "kubectl", "Etcd", "CoreDNS", "Calico / Flannel"], "High", "Medium", ["Systematic Thinking", "Problem Solving"]),
        ("Multi-Cloud Solutions Architect", ["AWS", "Azure", "GCP", "Enterprise Networking", "Cost Optimization"], "High", "High", ["Strategic Vision", "Communication"]),
        ("Serverless Solutions Architect", ["AWS Lambda", "API Gateway", "DynamoDB", "Step Functions", "CloudFormation"], "High", "Medium", ["Analytical Thinking", "Problem Solving"]),
        ("FinOps / Cloud Cost Analyst", ["AWS Cost Explorer", "Kubecost", "Reserved Instances", "Power BI", "SQL"], "High", "High", ["Attention to Detail", "Communication"]),
        ("Cloud Migration Engineer", ["AWS MGN / DMS", "VMware", "Storage Replication", "Cutover Planning", "Linux"], "High", "High", ["Teamwork", "Project Discipline"]),
        ("Hybrid Cloud Specialist", ["Azure Arc / AWS Outposts", "VPN / DirectConnect", "Active Directory", "Storage Sync"], "High", "Medium", ["Workplace Discipline", "Analytical Thinking"]),
        ("Cloud Disaster Recovery Engineer", ["Multi-Region Replication", "RTO / RPO Planning", "Terraform", "Backup Systems"], "High", "Medium", ["Stress Resilience", "Attention to Detail"]),
        ("Google Cloud Dataflow Engineer", ["Apache Beam", "GCP Dataflow", "BigQuery", "Pub/Sub", "Python/Java"], "High", "Medium", ["Analytical Thinking", "Problem Solving"]),
        ("Cloud Identity & Directory Specialist", ["Azure Entra ID", "AWS IAM Identity Center", "SAML/OIDC", "SCIM Provisioning"], "Medium", "Medium", ["Workplace Discipline", "Accuracy"]),
    ]),
    ("Cybersecurity", "SEC", [
        ("Malware Reverse Engineer", ["x86/x64 Assembly", "IDA Pro / Ghidra", "Static/Dynamic Analysis", "C/C++", "Sandboxing"], "High", "Low", ["Analytical Thinking", "Focus"]),
        ("Cloud Security Engineer (DevSecOps)", ["Terraform Security", "Checkov", "AWS Security Hub", "Docker Bench", "CI/CD"], "High", "Medium", ["Problem Solving", "Teamwork"]),
        ("Threat Intelligence Analyst (CTI)", ["Threat Feeds", "MITRE ATT&CK", "YARA Rules", "OSINT", "Report Writing"], "High", "High", ["Critical Thinking", "Communication"]),
        ("Digital Forensics & Incident Response (DFIR)", ["EnCase / Autopsy", "Memory Forensics (Volatility)", "Disk Imaging", "Chain of Custody"], "High", "Medium", ["Attention to Detail", "Integrity"]),
        ("Cryptography & PKI Engineer", ["RSA / ECC", "X.509 Certificates", "TLS/SSL Protocols", "OpenSSL", "Key Management (KMS)"], "High", "Low", ["Mathematical Precision", "Focus"]),
        ("GRC (Governance, Risk & Compliance) Analyst", ["ISO 27001", "NIST CSF", "Risk Assessments", "Audit Evidence", "Policy Documentation"], "Medium", "High", ["Communication", "Workplace Discipline"]),
        ("Industrial Control Systems (ICS/SCADA) Security Engineer", ["SCADA Protocols (Modbus/DNP3)", "OT Network Architecture", "Firewalls", "Physical Security"], "High", "Medium", ["Responsibility", "Vigilance"]),
        ("Red Team Engagement Operator", ["Active Directory Exploitation", "C2 Frameworks (Cobalt Strike)", "Social Engineering", "Evasion"], "High", "High", ["Creativity", "Lateral Thinking"]),
        ("Blue Team Defense Specialist", ["Sysmon", "Splunk SPL", "Endpoint Detection (EDR)", "Firewall Rules", "Hardening"], "High", "Medium", ["Vigilance", "Stress Resilience"]),
        ("Bug Bounty Hunter / Vulnerability Researcher", ["Web Security", "Burp Suite", "Source Code Auditing", "Recon Scripts", "Fuzzing"], "High", "Low", ["Tenacity", "Initiative"]),
    ]),
    ("DevOps & Reliability", "DEVOPS", [
        ("GitOps & ArgoCD Engineer", ["ArgoCD", "Kubernetes", "Helm", "Git", "Kustomize"], "High", "Medium", ["Systematic Thinking", "Automation Mindset"]),
        ("Observability & Telemetry Specialist", ["OpenTelemetry", "Prometheus", "Grafana", "Jaeger Tracing", "Loki"], "High", "Medium", ["Analytical Thinking", "Curiosity"]),
        ("Chaos Engineering Specialist", ["Chaos Mesh / Litmus", "Fault Injection", "SLO Monitoring", "Resilience Testing"], "High", "Medium", ["Problem Solving", "Stress Resilience"]),
        ("Continuous Compliance Engineer", ["Policy as Code (OPA/Gatekeeper)", "Terraform Compliance", "Kyverno", "Auditing"], "High", "Medium", ["Attention to Detail", "Workplace Discipline"]),
        ("Container Security Engineer", ["Trivy", "Falco", "Docker Hardening", "Kubernetes RBAC", "Distroless Images"], "High", "Medium", ["Vigilance", "Systematic Thinking"]),
    ]),
    ("Quality & Reliability", "QA", [
        ("Mobile QA Automation Engineer (Appium)", ["Appium", "Java / Python", "Android / iOS Testing", "Real Device Farms", "Git"], "High", "Medium", ["Attention to Detail", "Problem Solving"]),
        ("Security QA Tester", ["OWASP ZAP", "Postman", "Burp Suite", "Auth Flaw Testing", "SQLi/XSS Test Cases"], "High", "Medium", ["Critical Thinking", "Thoroughness"]),
        ("Accessibility (a11y) QA Specialist", ["Screen Readers (NVDA/VoiceOver)", "WCAG 2.1 Guidelines", "Color Contrast Tools", "Keyboard Nav Testing"], "Low", "High", ["Empathy", "Attention to Detail"]),
        ("Cross-Browser & Device Compatibility Specialist", ["BrowserStack / SauceLabs", "Responsive Testing", "CSS Debugging", "DOM Inspection"], "Medium", "Medium", ["Attention to Detail", "Patience"]),
        ("Data Migration QA Specialist", ["SQL Reconciliation Scripts", "Row Count & Hash Comparison", "ETL Verification", "Excel"], "High", "Medium", ["Attention to Detail", "Accuracy"]),
    ]),
    ("Product, Business & Operations", "PROD", [
        ("Technical Writer & API Documenter", ["Markdown", "OpenAPI / Swagger", "Git", "API Testing (Postman)", "Clear Technical English"], "Low", "High", ["Written Communication", "Empathy", "Clarity"]),
        ("IT Service Management (ITSM) Specialist", ["ITIL Framework", "ServiceNow / Jira Service Desk", "SLA Management", "Incident Routing"], "Medium", "High", ["Communication", "Workplace Discipline"]),
        ("Enterprise Solutions Engineer (Pre-Sales)", ["Technical Demos", "RFP Responses", "Cloud Architecture Basics", "Executive Communication"], "High", "High", ["Persuasive Communication", "Relationship Building"]),
        ("ERP Systems Analyst (SAP / Oracle)", ["SAP Modules (SD/MM/FICO) or Oracle ERP", "Business Workflows", "SQL", "User Training"], "Medium", "High", ["Structured Thinking", "Teamwork"]),
        ("Customer Success Engineer", ["Troubleshooting", "API Integration Guidance", "Client Escalations", "Technical Documentation"], "Medium", "High", ["Empathy", "Communication", "Problem Solving"]),
    ]),
    ("UI/UX & Digital Experience", "DES", [
        ("UX Researcher", ["Usability Testing", "User Interviews", "Persona Building", "Affinity Mapping", "Survey Design"], "Medium", "High", ["Empathy", "Active Listening", "Observation"]),
        ("Interaction Designer", ["Micro-interactions", "Figma / ProtoPie / Framer", "Animation Principles", "User Psychology"], "Medium", "High", ["Creativity", "User Empathy"]),
        ("Visual & Graphic UI Designer", ["Figma", "Adobe Illustrator / Photoshop", "Iconography", "Color Theory", "Typography"], "Low", "High", ["Creativity", "Aesthetic Taste"]),
        ("Motion UI Designer", ["Framer Motion", "Lottie Animations", "CSS Keyframes", "After Effects", "Web Performance"], "Medium", "Medium", ["Creativity", "Attention to Detail"]),
        ("Web Performance Specialist", ["Core Web Vitals", "Lighthouse", "JavaScript Bundle Optimization", "CDN Caching", "Lazy Loading"], "High", "Medium", ["Analytical Thinking", "Attention to Detail"]),
    ]),
    ("Embedded, Hardware & IoT", "EMB", [
        ("Automotive Embedded Software Engineer (AUTOSAR)", ["Embedded C", "AUTOSAR Architecture", "CAN / LIN Bus", "MISRA C Standards", "Vector CANoe"], "High", "Low", ["Safety Discipline", "Precision"]),
        ("Robotics Software Engineer (ROS / ROS2)", ["C++ / Python", "ROS / ROS2", "Kinematics & Path Planning", "Gazebo Simulator", "Linux"], "High", "Medium", ["Analytical Thinking", "Problem Solving"]),
        ("FPGA Design Engineer (VHDL / Verilog)", ["VHDL", "Verilog", "Xilinx Vivado", "Timing Constraints", "Signal Processing Basics"], "High", "Low", ["Mathematical Precision", "Patience"]),
        ("Smart Home IoT Engineer", ["Matter / Zigbee / Z-Wave Protocols", "Embedded C", "ESP32", "BLE Mesh", "Security"], "High", "Medium", ["Innovation", "Problem Solving"]),
        ("Medical Device Software Engineer", ["Embedded C / C++", "IEC 62304 Standards", "Risk Management", "Unit Testing", "Documentation"], "High", "Medium", ["Extreme Discipline", "Precision"]),
    ]),
    ("Database, Storage & FinTech", "FIN", [
        ("Blockchain Smart Contract Developer (Solidity)", ["Solidity", "Ethereum / EVM", "Hardhat / Foundry", "Web3.js / Ethers.js", "ERC Standards"], "High", "Medium", ["Analytical Thinking", "Security Consciousness"]),
        ("Smart Contract Security Auditor", ["Solidity Security Pitfalls", "Slither / Mythril", "Fuzz Testing", "Formal Verification", "DeFi Protocols"], "High", "Medium", ["Critical Thinking", "Tenacity"]),
        ("Payment Gateway Integration Engineer", ["Stripe / PayPal APIs", "Webhooks", "PCI-DSS Awareness", "Idempotency", "SQL"], "High", "High", ["Attention to Detail", "Reliability"]),
        ("Core Banking Systems Developer", ["COBOL / Java", "Transaction Processing", "ACID Compliance", "High Availability", "SQL"], "High", "Low", ["High Responsibility", "Workplace Discipline"]),
        ("Quantitative Risk Analyst", ["Value at Risk (VaR)", "Python / R", "Monte Carlo Simulations", "Stress Testing", "Probability"], "High", "Medium", ["Mathematical Precision", "Analytical Thinking"]),
    ]),
    ("Power Systems & Electrical Engineering", "PSE", [
        ("Power Systems Engineer", ["Power Systems Analysis", "Grid Stability", "Load Flow", "Fault Analysis", "IEC Standards"], "High", "High", ["Analytical Thinking", "Responsibility"]),
        ("Substation & Grid Engineer", ["Substation Design", "Protection & Control", "SCADA Systems", "Circuit Breakers", "Grounding"], "High", "Medium", ["Vigilance", "Systematic Thinking"]),
        ("Electrical Design Engineer", ["Electrical Schematics", "AutoCAD Electrical", "NFPA 70E", "Power Distribution", "Motor Control"], "High", "Medium", ["Attention to Detail", "Creativity"]),
        ("Testing & Commissioning Engineer", ["Testing Protocols", "Commissioning Procedures", "Safety Standards", "Documentation", "Measurement"], "High", "Medium", ["Precision", "Workplace Discipline"]),
        ("Control & Instrumentation Engineer", ["PID Controllers", "SCADA", "PLC Programming", "HMI Design", "Industrial Protocols"], "High", "High", ["Problem Solving", "Communication"]),
        ("Industrial Automation & PLC/SCADA Engineer", ["PLC Programming (Allen-Bradley, Siemens)", "HMI Development", "Industrial Networks", "Process Control", "RSLinx"], "High", "Medium", ["Automation Mindset", "Systematic Thinking"]),
        ("EV Powertrain & Charging Engineer", ["EV Battery Systems", "On-Board Charger", "DC Fast Charging", "Thermal Management", "Vehicle Integration"], "High", "High", ["Innovation", "Problem Solving"]),
        ("Power Electronics Engineer", ["DC-DC Converters", " inverters", "MOSFET/IGBT", "PWM Techniques", "Thermal Design"], "High", "Medium", ["Mathematical Precision", "Focus"]),
        ("Electrical Maintenance & Reliability Engineer", ["Preventive Maintenance", "Root Cause Analysis", "Thermal Imaging", "NFPA 70B", "Reliability Centered Maintenance"], "Medium", "Medium", ["Work Ethic", "Attention to Detail"]),
    ]),
    ("VLSI & Chip Design", "VLS", [
        ("VLSI Design Engineer", ["Verilog / VHDL", "FPGA Synthesis", "ASIC Design", "Static Timing Analysis", "Low Power Design"], "High", "Low", ["Mathematical Precision", "Patience"]),
        ("Design Verification Engineer", ["SystemVerilog", "UVM", "Verification Methodology", "DV Planning", "Covergroup"], "High", "Medium", ["Analytical Thinking", "Detail Orientation"]),
        ("FPGA Prototyping Engineer", ["FPGA Architecture", "High-Speed I/O", "DDR / Memory Interfaces", "Verification Boards", "Xilinx Vivado"], "High", "Low", ["Problem Solving", "Stress Resilience"]),
        ("Hardware & PCB Design Engineer", ["Analog/Digital PCB Design", "Schematic Capture", "EMI/EMC", "Layer Stack-up", "High-Speed Signaling"], "High", "Medium", ["Creativity", "Attention to Detail"]),
        ("RF & Antenna Engineer", ["RF Circuit Design", "Antenna Theory", "Microwave Engineering", "Link Budget", "Spectrum Analysis"], "High", "Medium", ["Analytical Thinking", "Problem Solving"]),
        ("Telecom / Wireless Engineer", ["5G / 4G Protocols", "Network Planning", "Channel Modeling", "Propagation Modeling", "Mass MIMO"], "High", "Medium", ["Communication", "Systematic Thinking"]),
        ("Embedded Software Engineer (VLSI)", ["Embedded C", "RTOS", "Device Drivers", "Hardware-Software Co-Design", "Debugging"], "High", "Medium", ["Analytical Thinking", "Problem Solving"]),
        ("Electronics Test & Validation Engineer", ["Test Planning", "Automated Test Equipment", "Boundary Scan", "Functional Validation", "Troubleshooting"], "High", "Medium", ["Attention to Detail", "Problem Solving"]),
        ("IoT & Sensor Systems Engineer", ["IoT Protocols", "Sensor Integration", "Wireless Mesh", "Edge Computing", "Power Management for IoT"], "Medium", "Medium", ["Innovation", "Problem Solving"]),
    ]),
    ("Mechanical Design & Manufacturing", "MDM", [
        ("Mechanical Design / CAD Engineer", ["3D CAD (SolidWorks / AutoCAD)", "Geometric Dimensioning & Tolerancing", "FEA / Stress Analysis", "Product Design", "Assembly Modeling"], "High", "Medium", ["Creativity", "Attention to Detail"]),
        ("Manufacturing / Production Engineer", ["Lean Manufacturing", "Process Optimization", "Six Sigma", "Production Planning", "Quality Control"], "High", "High", ["Problem Solving", "Leadership"]),
        ("Quality Assurance / Metrology Engineer", ["CMM Inspection", "Gage Calibration", "Statistical Process Control", "Quality Standards", "Metrology"], "Medium", "Medium", ["Attention to Detail", "Analytical Thinking"]),
        ("Plant Maintenance / Reliability Engineer", ["Preventive Maintenance", "Root Cause Analysis", "Thermal Imaging", "Reliability Centered Maintenance", "OSHA Standards"], "Medium", "Medium", ["Work Ethic", "Attention to Detail"]),
        ("HVAC / Thermal Systems Engineer", ["Heat Transfer", "Fluid Mechanics", "Thermal Analysis", "HVAC Design", "Energy Efficiency"], "Medium", "Medium", ["Problem Solving", "Systematic Thinking"]),
        ("Tooling / Jig & Fixture Designer", ["Tooling Design", "Jig Fixture Design", "Manufacturing Processes", "3D Printing", "Materials Selection"], "Medium", "Low", ["Creativity", "Attention to Detail"]),
        ("Industrial / Lean Process Engineer", ["Lean Manufacturing", "Value Stream Mapping", "Process Improvement", "5S", "Workflow Optimization"], "High", "High", ["Problem Solving", "Leadership"]),
        ("Supply Chain & Procurement Engineer", ["Sourcing", "Vendor Management", "Inventory Control", "Logistics", "Cost Analysis"], "Medium", "Medium", ["Communication", "Decision Making"]),
        ("Automotive / Powertrain Engineer", ["Powertrain Systems", "Transmission Design", "Engine Mapping", "Emission Controls", "Vehicle Dynamics"], "High", "High", ["Innovation", "Problem Solving"]),
    ]),
    ("Civil Engineering & Infrastructure", "CEI", [
        ("Site Engineer / Construction Engineer", ["Construction Management", "Site Supervision", "Safety Protocols", "Daily Reporting", "Blueprint Reading"], "High", "Medium", ["Leadership", "Problem Solving"]),
        ("Structural Design Engineer", ["Structural Analysis", "RCC Design", "Steel Design", "Limit State Method", "Software (Etabs/Staad)"], "High", "Medium", ["Analytical Thinking", "Precision"]),
        ("Quantity Surveyor / Estimator", ["BOQ Preparation", "Rate Analysis", "Contract Management", "Cost Control", "Tendering"], "Medium", "High", ["Structured Thinking", "Teamwork"]),
        ("Planning & Billing Engineer", ["Project Planning", "Billing Processes", "Earned Value Management", "Contract Terms", "Scheduling"], "Medium", "Medium", ["Organizational Skills", "Attention to Detail"]),
        ("Geotechnical Engineer", ["Soil Mechanics", "Foundation Design", "Site Investigation", "Slope Stability", "Ground Improvement"], "High", "Medium", ["Analytical Thinking", "Field Work"]),
        ("Transportation / Highway Engineer", ["Highway Design", "Traffic Engineering", "Geometric Design", "Road Safety", "MUTCD"], "Medium", "Medium", ["Problem Solving", "Systematic Thinking"]),
        ("Construction Project Engineer", ["Project Scheduling", "Resource Allocation", "Risk Management", "Contract Administration", "Site Coordination"], "High", "High", ["Leadership", "Communication"]),
        ("BIM / Civil CAD Engineer", ["BIM Modeling (Revit / Civil 3D)", "3D Coordination", "Clash Detection", "Documentation", "GIS Integration"], "High", "High", ["Creativity", "Attention to Detail"]),
        ("Water Resources / Hydraulic Engineer", ["Hydrology", "Open Channel Flow", "River Analysis", "Flood Modeling", "Water Supply Design"], "High", "Medium", ["Analytical Thinking", "Problem Solving"]),
        ("QA / QC & Materials Testing Engineer", ["Concrete Testing", "Soil Testing", "Material Properties", "Quality Standards", "Non-Destructive Testing"], "Medium", "Medium", ["Attention to Detail", "Analytical Thinking"]),
    ]),
    ("Chemical Engineering & Process", "CHE", [
        ("Process Engineering", ["Process Design", "PID", "Process Simulation (Aspen HYSYS / ChemCAD)", "Safety Analysis", "Hazard Identification"], "High", "High", ["Problem Solving", "Analytical Thinking"]),
        ("Plant Operations Engineer", ["Plant Operation", "Process Control", "Turnaround Maintenance", "Safety Protocols", "Utilities Management"], "Medium", "Medium", ["Vigilance", "Systematic Thinking"]),
        ("Quality Control Engineer", ["Quality Management Systems", "ISO 9001", "Statistical Process Control", "SOP Compliance", "Analysis"], "Medium", "Medium", ["Attention to Detail", "Analytical Thinking"]),
        ("Safety / HSE Engineer", ["Occupational Health", "Risk Assessment", "Process Safety Management", "Incident Investigation", "Compliance (EPA/OSHA)"], "High", "High", ["Workplace Discipline", "Integrity"]),
        ("R&D Lab Engineer", ["Laboratory Techniques", "Experimental Design", "Analytical Instruments", "Data Analysis", "Documentation"], "High", "Medium", ["Creativity", "Analytical Thinking"]),
        ("Chemical Process Design Engineer", ["Process Flow Diagrams", "Piping & Instrumentation", "Equipment Sizing", "Material Selection", "Energy Integration"], "High", "High", ["Problem Solving", "Systematic Thinking"]),
        ("Petrochemical Operations Engineer", ["Refinery Operations", "Cracking / Catalytic Processes", "Fractionation", "Utilities", "Safety Systems"], "Medium", "Medium", ["Vigilance", "Systematic Thinking"]),
        ("Environmental & Waste Management Engineer", ["Waste Treatment", "Environmental Regulations", "Emissions Control", "Remediation Technologies", "Sustainability"], "Medium", "Medium", ["Analytical Thinking", "Workplace Discipline"]),
    ]),
]

# Generate extended roles dynamically to exceed 260+ entries
def _build_full_catalog() -> List[Dict[str, Any]]:
    catalog = list(CAREER_ROLES_CATALOG)
    role_counter = len(catalog) + 1
    
    for domain_name, code_prefix, role_templates in DOMAIN_TEMPLATES:
        for title, skills, apt_rel, comm_rel, traits in role_templates:
            role_code = f"{code_prefix}_{role_counter:03d}"
            catalog.append({
                "role_code": role_code,
                "title": title,
                "domain": domain_name,
                "description": f"Specialized professional responsible for {title.lower()} tasks, applying industry standard methodologies, modern toolchains, and collaborative delivery.",
                "required_skills": skills[:3],
                "preferred_skills": skills[3:] if len(skills) > 3 else skills,
                "technical_skills": skills,
                "soft_skills": ["Problem Solving", "Collaboration", "Continuous Learning"],
                "aptitude_relevance": apt_rel,
                "communication_relevance": comm_rel,
                "psychometric_traits": traits,
                "education_relevance": "B.E./B.Tech, MCA, BCA, or allied degree",
                "is_entry_level": True,
                "related_roles": [f"{domain_name} Associate", "Technology Specialist"]
            })
            role_counter += 1
            
    # Add additional domain sets if needed to ensure 260+
    extra_domains = [
        ("Emerging Technologies & AR/VR", "XR", [
            "AR/VR Interaction Designer", "Metaverse World Builder", "Spatial Computing Engineer", "WebXR Developer", 
            "3D Asset Pipeline Engineer", "Haptic Systems Developer", "Photogrammetry Specialist", "Volumetric Capture Engineer",
            "Virtual Production Technician", "Digital Twin Architect", "Drone Software Engineer", "Sensor Fusion Engineer",
            "Humanoid Robotics Integrator", "Autonomous Navigation Specialist", "Edge Computer Vision Specialist", "NeuroTech BCI Researcher",
            "Wearable Technology Developer", "Smart City Systems Engineer", "CleanTech Energy Analyst", "Agritech Drone Operator"
        ]),
        ("IT Operations & Technical Support", "IT", [
            "Enterprise Desktop Administrator", "Tier 2 Helpdesk Engineer", "IT Asset & License Manager", "Mobile Device Management (MDM) Specialist",
            "Unified Communications Engineer", "VoIP & SIP Protocol Specialist", "Data Center Operations Technician", "Storage Area Network (SAN) Admin",
            "Linux System Administrator", "Windows Active Directory Administrator", "IT Disaster Recovery Coordinator", "Endpoint Security Administrator",
            "Virtualization Engineer (VMware/KVM)", "Print & Peripherals Server Admin", "Enterprise Backup Administrator", "Network Cabling & Fiber Specialist",
            "IT Procurement & Vendor Specialist", "IT Change Management Officer", "Workplace Technology Specialist", "Incident Management Dispatcher"
        ]),
        ("E-Commerce & Digital Marketing Tech", "MKTG", [
            "Growth Marketing Engineer", "SEO Technical Auditor", "Conversion Rate Optimization (CRO) Specialist", "Marketing Automation Specialist (HubSpot/Marketo)",
            "Web Analytics Tag Specialist (GTM)", "AdTech Operations Engineer", "Email Deliverability Engineer", "Customer Data Platform (CDP) Specialist",
            "E-Commerce Catalog Operations Lead", "Shopify Theme & App Developer", "WooCommerce Specialist", "Amazon Marketplace Tech Specialist",
            "Influencer Tech Platform Manager", "Affiliate Tracking Specialist", "Marketing Pipeline QA Analyst", "Digital Media Asset Coordinator",
            "Programmatic Bidding Specialist", "Web Personalization Engineer", "Omnichannel Commerce Specialist", "Product Feed Optimization Specialist"
        ]),
        ("Bioinformatics & HealthTech", "BIO", [
            "Bioinformatics Pipeline Engineer", "Computational Biology Specialist", "Genomic Data Analyst", "Health Informatics Specialist",
            "DICOM / Medical Imaging Pipeline Developer", "HL7 / FHIR Integration Engineer", "Biomedical Signal Processing Engineer", "Telehealth Platform Developer",
            "Clinical Decision Support Specialist", "Laboratory Information System (LIMS) Developer", "Biotech Software QA Engineer", "Drug Discovery ML Specialist",
            "Medical Device Firmware QA Specialist", "Patient Monitoring Systems Engineer", "Biomarker Discovery Analyst", "Epidemiological Modeler"
        ]),
        ("Gaming & Interactive Media", "GAME", [
            "Gameplay Programmer", "Level Design Scripting Specialist", "Shader & Graphics Programmer", "Game Physics Engineer",
            "Online Multiplayer Network Engineer", "Game UI/UX Programmer", "Game Sound & Audio Programmer", "Game QA & Bug Triager",
            "Game Build Pipeline Engineer", "Monetization & Economy Designer", "LiveOps Game Specialist", "VR Game Mechanic Developer",
            "Narrative Design Scriptwriter", "Game Security & Anti-Cheat Engineer", "Procedural World Generation Specialist", "Animation Rigger & Programmer"
        ]),
        ("Energy, GreenTech & Sustainability", "GREEN", [
            "Smart Grid Software Engineer", "EV Battery Management System (BMS) Developer", "Solar Farm Telemetry Analyst", "Carbon Accounting Software Analyst",
            "Energy Trading Algorithm Specialist", "Wind Turbine IoT Monitoring Engineer", "HVAC Automation Specialist", "Smart Metering Protocol Engineer",
            "Sustainability Data Reporter", "Environmental Impact Modeler"
        ])
    ]

    for domain_name, code_prefix, title_list in extra_domains:
        for idx, title in enumerate(title_list, 1):
            role_code = f"{code_prefix}_{idx:03d}"
            catalog.append({
                "role_code": role_code,
                "title": title,
                "domain": domain_name,
                "description": f"Professional responsible for {title.lower()} engineering and operational deliverables, utilizing modern technical standards.",
                "required_skills": ["Domain Fundamentals", "Data Processing", "Problem Solving", "Communication"],
                "preferred_skills": ["Python / Tools", "Cloud Basics", "Specialized Protocols"],
                "technical_skills": ["Domain Architecture", "Analysis & Engineering", "Software Toolchains"],
                "soft_skills": ["Teamwork", "Attention to Detail", "Learning Agility"],
                "aptitude_relevance": "Medium",
                "communication_relevance": "Medium",
                "psychometric_traits": ["Analytical Thinking", "Problem Solving", "Adaptability"],
                "education_relevance": "B.E./B.Tech, B.Sc, BCA, MCA, or relevant STEM degree",
                "is_entry_level": True,
                "related_roles": [f"{domain_name} Associate", "Systems Specialist"]
            })

    return catalog

FULL_CAREER_ROLES = _build_full_catalog()
CAREER_ROLES_CATALOG = FULL_CAREER_ROLES

class CareerLibraryService:
    DEFAULT_ROLES = FULL_CAREER_ROLES
    CAREER_ROLES_CATALOG = FULL_CAREER_ROLES

    @staticmethod
    def seed_roles(db: Session) -> int:
        """Seed all 260+ career roles into database if table is empty or missing roles."""
        existing_count = db.query(CareerRole).count()
        if existing_count >= len(FULL_CAREER_ROLES):
            return existing_count
            
        existing_codes = {r.role_code for r in db.query(CareerRole.role_code).all()}
        new_roles = []
        
        for r_dict in FULL_CAREER_ROLES:
            if r_dict["role_code"] not in existing_codes:
                new_roles.append(CareerRole(
                    role_code=r_dict["role_code"],
                    title=r_dict["title"],
                    domain=r_dict["domain"],
                    description=r_dict["description"],
                    required_skills=r_dict["required_skills"],
                    preferred_skills=r_dict["preferred_skills"],
                    technical_skills=r_dict["technical_skills"],
                    soft_skills=r_dict["soft_skills"],
                    aptitude_relevance=r_dict["aptitude_relevance"],
                    communication_relevance=r_dict["communication_relevance"],
                    psychometric_traits=r_dict["psychometric_traits"],
                    education_relevance=r_dict["education_relevance"],
                    is_entry_level=r_dict["is_entry_level"],
                    related_roles=r_dict["related_roles"]
                ))
        if new_roles:
            db.add_all(new_roles)
            db.commit()
            
        return db.query(CareerRole).count()

    @staticmethod
    def seed_career_roles_if_needed(db: Session) -> int:
        return CareerLibraryService.seed_roles(db)

    @staticmethod
    def get_all_roles(db: Session, domain: Optional[str] = None, search: Optional[str] = None) -> List[CareerRole]:
        query = db.query(CareerRole)
        if domain:
            query = query.filter(CareerRole.domain.ilike(f"%{domain}%"))
        if search:
            query = query.filter(
                (CareerRole.title.ilike(f"%{search}%")) |
                (CareerRole.domain.ilike(f"%{search}%")) |
                (CareerRole.description.ilike(f"%{search}%"))
            )
        return query.order_by(CareerRole.domain, CareerRole.title).all()

    @staticmethod
    def calculate_evidence_based_alignment(
        student_scores: Optional[Dict[str, float]] = None,
        psychometric_traits: Optional[Dict[str, float]] = None,
        role: Any = None,
        scores: Optional[Dict[str, float]] = None,
        psy_traits: Optional[Dict[str, float]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Calculates transparent, evidence-grounded role alignment score (0-100)
        based on technical accuracy, aptitude fit, verbal communication, and psychometric trait coverage.
        Handles both ORM CareerRole instances and dictionary role definitions.
        """
        s_scores = student_scores or scores or {}
        p_traits = psychometric_traits or psy_traits or {}

        tech_score = float(s_scores.get("technical", s_scores.get("technical_score", 50.0)) if isinstance(s_scores.get("technical"), (int, float)) else 50.0)
        apt_score = float(s_scores.get("aptitude", s_scores.get("aptitude_score", 50.0)) if isinstance(s_scores.get("aptitude"), (int, float)) else 50.0)
        verbal_score = float(s_scores.get("verbal", s_scores.get("verbal_score", 50.0)) if isinstance(s_scores.get("verbal"), (int, float)) else 50.0)
        
        # Attribute extractors for dict or object
        def get_attr(obj, key, default=None):
            if hasattr(obj, key):
                val = getattr(obj, key)
                return val if val is not None else default
            if isinstance(obj, dict):
                return obj.get(key, default)
            return default

        apt_relevance = get_attr(role, "aptitude_relevance", "Medium")
        comm_relevance = get_attr(role, "communication_relevance", "Medium")
        matching_traits = get_attr(role, "psychometric_traits", []) or []

        # 1. Aptitude component weight
        apt_weight = 0.35 if apt_relevance == "High" else 0.20
        # 2. Verbal / communication component weight
        comm_weight = 0.30 if comm_relevance == "High" else 0.15
        # 3. Technical domain component weight
        tech_weight = 0.35
        # 4. Psychometric trait alignment weight
        psycho_weight = 1.0 - (apt_weight + comm_weight + tech_weight)
        if psycho_weight < 0.1:
            psycho_weight = 0.1
            
        # Normalize psychometric match
        if matching_traits:
            trait_scores = [p_traits.get(t, 50.0) for t in matching_traits]
            psycho_avg = sum(trait_scores) / len(trait_scores)
        else:
            psycho_avg = 65.0
            
        raw_alignment = (
            (tech_score * tech_weight) +
            (apt_score * apt_weight) +
            (verbal_score * comm_weight) +
            (psycho_avg * psycho_weight)
        )
        alignment_pct = round(max(10.0, min(99.0, raw_alignment)), 1)
        
        if alignment_pct >= 75.0:
            level = "Strong Alignment"
            badge_color = "emerald"
        elif alignment_pct >= 60.0:
            level = "Moderate Alignment"
            badge_color = "amber"
        else:
            level = "Development Required"
            badge_color = "slate"
            
        # Generate evidence-grounded explanation
        reasons = []
        if tech_score >= 70:
            reasons.append(f"Demonstrated solid technical grasp ({tech_score:.0f}%) matching core engineering prerequisites.")
        else:
            reasons.append(f"Technical foundations ({tech_score:.0f}%) indicate focused practice needed on core domain topics.")
            
        if apt_score >= 70:
            reasons.append(f"Strong quantitative & logical agility ({apt_score:.0f}%) aligns with analytical role expectations.")
            
        if verbal_score >= 70 and comm_relevance == "High":
            reasons.append(f"Clear verbal proficiency ({verbal_score:.0f}%) supports required client and cross-functional interaction.")
            
        if psycho_avg >= 75:
            top_traits = [t for t in matching_traits if p_traits.get(t, 0) >= 70]
            if top_traits:
                reasons.append(f"Psychometric indicators highlight natural strengths in {', '.join(top_traits)}.")
                
        reason_text = " ".join(reasons)
        
        return {
            "role_id": get_attr(role, "id"),
            "role_code": get_attr(role, "role_code", "ROLE_001"),
            "title": get_attr(role, "title", "Software Engineer"),
            "domain": get_attr(role, "domain", "Software Engineering"),
            "alignment_percentage": alignment_pct,
            "alignment_level": level,
            "badge_color": badge_color,
            "reason": reason_text,
            "required_skills": get_attr(role, "required_skills", []) or [],
            "preferred_skills": get_attr(role, "preferred_skills", []) or [],
            "psychometric_traits": matching_traits,
            "related_roles": get_attr(role, "related_roles", []) or []
        }
