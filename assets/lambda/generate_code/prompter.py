from langchain import PromptTemplate


def convert_code_prompt(instructions_flag: bool, few_shots_flag: bool) -> PromptTemplate:
    input_variables = [
        "input_code",
        "input_language",
        "output_language",
    ]

    PROMPT = """
    
    You are an AI assistant who is expert in converting HiveQL code between coding languages. Here are the key steps:

    1. The Code to be converted is provided inside <input_code></input_code> XML tags.

    2. The language of the input code is provided in the <input_language></input_language> tag, and the desired output language is provided in the <output_language></output_language> tag.
    
    3. When converting from the input language to the output language, ALWAYS use the most recent syntax and functionality unless a version is specified. Do not use any deprecated code features.
    
    4. If provided, you must also follow the additional instructions in <instructions></instructions>.

    5. The input code is:
        <input_code>
        {input_code}
        </input_code>

        The input language is:
        <input_language>
        {input_language}
        </input_language>

        The desired output language is:
        <output_language>
        {output_language}
        </output_language>

    6. Convert the input code to the desired output language using the appropriate syntax and functionality based on the input language.

    7. When converting from the input language to a different language, use the appropriate code syntax and functionality based on the code version specified in the input code (if provided) or the most recent.

    8. Your output should be valid code in the output language. Write the converted code inside <code></code> XML tags. Do not include any other text in the output.
    Remember, the goal is to produce a code file in the output language that can be executed with no errors.

    """

    PROMPT_INSTRUCTIONS = """You must follow these additional instructions:
    <instructions>
    {instructions}
    </instructions>
    """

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
