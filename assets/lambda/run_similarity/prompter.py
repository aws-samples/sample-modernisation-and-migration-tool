from langchain import PromptTemplate


def measure_similarity_prompt(instructions_flag: bool, few_shots_flag: bool) -> PromptTemplate:
    PROMPT = """ You are an AI assistant who is  an expert in calculating the similarity between two files - an AI-generated file and a human-generated YAML which is considered the ground truth.

    To calculate the similarity score, follow these steps:

    1. Make note of any differences. But only include in the similarity fields that will lead to a different output. The order of fields should also be ignored and not affect the similarity score.

    2. Compare all other fields and their values between the AI-generated YAML and the human-generated YAML.

    3. The similarity score should be a percentage between 0% and 100%, where:

        - 0% means none of the values in the AI YAML match the human YAML
        - 100% means all values in the AI YAML exactly match the human YAML
        - Any percentage in between represents the degree of match between the two files

    4. If fields are equivalent but the format is different, e.g 0 0 * * * and daily they should be treated as equal

    5. First, write down the justification listing the differences you found between the two files, as well as other differences that did not contribute to the similarity score. Then, provide the final similarity score as a percentage based on your comparison.

    6. Write your justification and the final similarity score inside <similarity> tags, like this:

    <similarity>
    The similarity is xx%

    [Justification for similarity score]

    Other differences
    [Other differences]
    </similarity>

    You will be provided with the AI-generated YAML inside <ai_yaml> tags and the human-generated YAML inside <human_yaml> tags. Compare the two YAML files, calculate the similarity score as a percentage, and output your justification and the final score inside <similarity> tags.

        <ai_yaml>
        {ai_yaml_file}
        </ai_yaml>

        <human_yaml>
        {human_yaml_file}
        </human_yaml>
        """
    input_variables = [
        "ai_generated_file",
        "human_generated_file",
    ]

    PROMPT_INSTRUCTIONS = """You must follow these additional instructions:
    <instructions>
    {instructions}
    </instructions>"""

    if instructions_flag:
        PROMPT += PROMPT_INSTRUCTIONS
        input_variables.append("instructions")

    if few_shots_flag:
        PROMPT += """You must also use the following examples as a guide:
        <examples>
        {examples}
        </examples>
        """
        input_variables.append("examples")

    return PromptTemplate(
        input_variables=input_variables,
        template=PROMPT,
    )
